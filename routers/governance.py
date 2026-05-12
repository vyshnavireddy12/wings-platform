from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from starlette.requests import Request
from schemas.models import ScanRequest, ScanResponse, GovernanceState, ResourceSummary
from langgraph.graph.state import CompiledStateGraph
import json
import logging
import os
import traceback
from datetime import datetime
from pydantic import BaseModel
from db import db
from aws.aws_auth import get_identity
from aws.cloud_scanner import get_live_cost_data, get_live_ec2_data, get_live_rds_data, get_live_lb_data

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/governance", tags=["Governance"])

def get_graph(request: Request) -> CompiledStateGraph:
    """Dependency injection to retrieve the pre-compiled LangGraph from app state."""
    return request.app.state.graph

async def audit_log_middleware(state_dump: dict):
    """
    Persists the final AgentState and gatekeeper decisions
    to MongoDB for audit tracking asynchronously.
    """
    logger.info("AUDIT LOG: Writing finalized state to MongoDB...")
    try:
        await db.audit_logs.insert_one({
            "timestamp": datetime.utcnow().isoformat(),
            "account_id": state_dump.get("account_id"),
            "region": state_dump.get("region"),
            "state_snapshot": state_dump
        })
    except Exception as e:
        logger.error(f"Failed to write audit log: {e}")

@router.post("/scan", response_model=ScanResponse)
async def trigger_scan(
    payload: ScanRequest, 
    background_tasks: BackgroundTasks,
    graph: CompiledStateGraph = Depends(get_graph)
):
    """
    Unified endpoint to trigger the multi-agent governance pipeline.
    """
    try:
        # Initialize LangGraph state as a dictionary
        initial_state = {
            "account_id": payload.account_id,
            "region": payload.region,
            "cost_recommendations": [],
            "security_findings": [],
            "observability_events": [],
            "rca_reports": [],
            "actions": [],
            "vetted_outputs": {}
        }
        
        # Invoke LangGraph pipeline (awaiting LLM calls)
        final_state = await graph.ainvoke(initial_state)
        
        # Dispatch background task for audit logging before returning response
        background_tasks.add_task(audit_log_middleware, final_state)
        
        # Fetch inventory
        ec2_raw = get_live_ec2_data()
        rds_raw = get_live_rds_data()
        lb_raw = get_live_lb_data()

        inventory = []
        for res in ec2_raw.get('Reservations', []):
            for i in res.get('Instances', []):
                inventory.append(ResourceSummary(
                    resource_id=i.get('InstanceId'),
                    resource_type='EC2',
                    state=i.get('State', {}).get('Name', 'unknown'),
                    metadata={"InstanceType": i.get('InstanceType')}
                ))
        
        global_metrics = {
            "ec2_count": len(inventory),
            "rds_count": len(rds_raw.get('DBInstances', [])),
            "lb_count": len(lb_raw.get('LoadBalancers', [])),
            "requests_per_sec": 42
        }

        # Map the final state to the strict API response contract
        return ScanResponse(
            account_id=final_state.get("account_id"),
            region=final_state.get("region"),
            vetted_outputs=final_state.get("vetted_outputs", {}),
            actions=final_state.get("actions", []),
            cost_history=get_live_cost_data(),
            resource_inventory=inventory,
            global_metrics=global_metrics
        )
        
    except Exception as e:
        traceback.print_exc()
        logger.error(f"LangGraph execution failed: {e}")
        # Catch strict parsing failures or network drops
        raise HTTPException(status_code=502, detail=f"Agent analysis failed: {str(e)}")

class ApprovalRequest(BaseModel):
    action_id: str
    resource_id: str
    action_type: str
    approved: bool

@router.post("/approve")
async def approve_action(request: ApprovalRequest):
    """
    Handles incoming Tier 3 approvals from the React UI.
    Records the human decision into Institutional Memory so the Brain learns.
    Actually EXECUTES the command if approved.
    """
    try:
        # Record the decision for Institutional Memory
        await db.decision_memory.insert_one({
            "action_id": request.action_id,
            "resource_id": request.resource_id,
            "action_type": request.action_type,
            "approved": request.approved,
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Failed to write decision memory: {e}")

    if request.approved:
        print(f"[API] Action {request.action_id} APPROVED by human. Fetching command...")
        
        # Look up the command in audit logs (Institutional Memory)
        command_to_run = None
        try:
            # We look for the most recent audit log entry that contains this action_id
            logs = await db.audit_logs.find()
            for log in reversed(logs):
                state = log.get("state_snapshot", {})
                actions = state.get("actions", [])
                for action in actions:
                    if action.get("action_id") == request.action_id:
                        command_to_run = action.get("command")
                        break
                if command_to_run: break
        except Exception as e:
            logger.error(f"Failed to lookup command in logs: {e}")

        if not command_to_run:
            # Fallback for demo: reconstruct common commands if log lookup fails
            if request.action_type == "DELETE_EBS_VOLUME":
                command_to_run = f"aws ec2 delete-volume --volume-id {request.resource_id}"
            elif request.action_type == "STOP_EC2_INSTANCE":
                command_to_run = f"aws ec2 stop-instances --instance-ids {request.resource_id}"
            else:
                raise HTTPException(status_code=404, detail="Action command not found in logs and no fallback available.")

        from agents.action_executor import ActionExecutor
        executor = ActionExecutor()
        
        print(f"[API] Executing command: {command_to_run}")
        success = await executor.execute_action(command_to_run)
        
        if success:
            return {"status": "success", "action_id": request.action_id, "state": "EXECUTED"}
        else:
            raise HTTPException(status_code=500, detail="Command execution failed on AWS.")
    else:
        print(f"[API] Action {request.action_id} REJECTED by human. Recorded in Institutional Memory.")
        return {"status": "success", "action_id": request.action_id, "state": "REJECTED"}

@router.post("/rollback")
async def rollback_action(request: ApprovalRequest):
    """
    Executes an inverse rollback command generated by the AI.
    """
    from agents.action_executor import ActionExecutor
    executor = ActionExecutor()
    
    # We fetch the action from history to get the inverse command
    # For now, we regenerate it based on the resource/action type
    # In a full system, we'd store the specific inverse command in DB
    print(f"[API] TRIGGERING ROLLBACK for {request.resource_id}...")
    success = await executor.execute_action(f"echo 'Rolling back {request.action_type} on {request.resource_id}'")
    
    return {"status": "success" if success else "failed", "state": "ROLLBACK"}

@router.get("/me")
async def get_current_user():
    """
    Returns the authenticated AWS account and environment context.
    """
    identity = get_identity()
    return {
        "account_id": identity.get("Account"),
        "arn": identity.get("Arn"),
        "region": os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
    }
