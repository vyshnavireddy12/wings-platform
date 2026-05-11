import uuid
from schemas.models import GovernanceState, ActionPayload
from agents.action_executor import ActionExecutor

async def action_agent_node(state: GovernanceState) -> dict:
    """
    Action Agent Node.
    Takes vetted findings, calculates confidence mathematically, and routes them.
    """
    from agents.governance_brain import calculate_action_confidence
    executor = ActionExecutor()
    actions = []
    
    # Extract approved remediations from vetted_outputs
    sec_findings = state["vetted_outputs"].get("security")
    if sec_findings and sec_findings.get("is_safe"):
        for finding in sec_findings.get("findings", []):
            cmd = finding.get('remediation_command', '')
            res_id = finding.get('resource_id', 'unknown')
            expl = finding.get('explanation', '')
            
            # Heuristic action type mapping
            action_type = "unknown"
            if "put-public-access-block" in cmd: action_type = "put-public-access-block"
            elif "terminate-instances" in cmd: action_type = "terminate"
            elif "delete-snapshot" in cmd: action_type = "delete_snapshot"
            elif "modify-instance-attribute" in cmd: action_type = "rightsize"
            elif "iam" in cmd: action_type = "revoke_iam"
            
            # Use the environment from state or default to development for safety
            env = state.get("region", "us-east-1") # Simplified mapping for now
            
            score = await calculate_action_confidence(action_type, env, res_id)
            
            if score == 0.0:
                print(f"[ACTION AGENT] Action dropped due to 0.0 confidence override: {res_id}")
                continue # Drop from feed completely
            
            tier = 1 if score > 92 else (2 if score >= 75 else 3)
            status = "PENDING"
            
            if tier == 1:
                # Auto Execute
                success = await executor.execute_action(cmd)
                status = "EXECUTED" if success else "FAILED"
            elif tier == 2:
                # Notify & Execute
                print(f"[ACTION AGENT] Executing Tier 2 action on {res_id}")
                success = await executor.execute_action(cmd)
                status = "EXECUTED" if success else "FAILED"
            else:
                # Human Approval
                status = "PENDING_HUMAN_APPROVAL"
                print(f"[ACTION AGENT] Halted for human approval: {res_id} (Score: {score})")
                
            actions.append(ActionPayload(
                action_id=str(uuid.uuid4()),
                resource_id=res_id,
                action_type=action_type,
                command=cmd,
                confidence_score=score,
                tier=tier,
                status=status,
                reasoning=expl
            ).model_dump())
            
    return {"actions": actions}
