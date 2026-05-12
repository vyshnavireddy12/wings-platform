import uuid
from schemas.models import GovernanceState, ActionPayload, CostOptimizationRecommendation, SecurityFinding
from agents.action_executor import ActionExecutor

async def action_agent_node(state: GovernanceState) -> dict:
    """
    Action Agent Node.
    Takes vetted findings, calculates confidence mathematically, and routes them.
    """
    from agents.governance_brain import calculate_action_confidence, _strict_safety_gatekeeper_cost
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
            if "put-public-access-block" in cmd: action_type = "BLOCK_S3_PUBLIC_ACCESS"
            elif "terminate-instances" in cmd: action_type = "STOP_EC2_INSTANCE"
            elif "delete-snapshot" in cmd: action_type = "delete_snapshot"
            elif "modify-instance-attribute" in cmd: action_type = "rightsize"
            elif "iam" in cmd: action_type = "revoke_iam"
            elif "revoke-security-group-ingress" in cmd: action_type = "REVOKE_SG_RULE"
            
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
                
            try:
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
            except Exception as e:
                print(f"[ACTION AGENT] Validation failed for security action {res_id}: {e}")
            
    # Extract remediations from Cost findings
    cost_findings_data = state["vetted_outputs"].get("cost")
    if cost_findings_data:
        for recommendation in cost_findings_data.get("findings", []):
            # Check safety per recommendation
            pydantic_rec = CostOptimizationRecommendation(**recommendation) if isinstance(recommendation, dict) else recommendation
            if not _strict_safety_gatekeeper_cost(pydantic_rec):
                print(f"[ACTION AGENT] Skipping unsafe cost action: {pydantic_rec.resource_id}")
                continue
                
            res_id = pydantic_rec.resource_id
            action_type_raw = pydantic_rec.action_type.lower()
            reasoning = pydantic_rec.reasoning
            
            action_type = "unknown"
            if "delete" in action_type_raw: 
                action_type = "DELETE_EBS_VOLUME"
                cmd = f"aws ec2 delete-volume --volume-id {res_id}"
            elif "terminate" in action_type_raw or "stop" in action_type_raw: 
                action_type = "STOP_EC2_INSTANCE"
                cmd = f"aws ec2 stop-instances --instance-ids {res_id}"
            else:
                cmd = f"echo 'Cost action {action_type_raw} on {res_id}'"
            
            score = await calculate_action_confidence(action_type, "production", res_id)
            tier = 1 if score > 92 else (2 if score >= 75 else 3)
            
            # For cost, we usually want human approval unless confidence is extremely high
            status = "PENDING_HUMAN_APPROVAL" if tier == 3 else "EXECUTED"
            
            try:
                actions.append(ActionPayload(
                    action_id=str(uuid.uuid4()),
                    resource_id=res_id,
                    action_type=action_type,
                    command=cmd,
                    confidence_score=score,
                    tier=tier,
                    status=status,
                    reasoning=reasoning
                ).model_dump())
            except Exception as e:
                print(f"[ACTION AGENT] Validation failed for cost action {res_id}: {e}")
            
    return {"actions": actions}
