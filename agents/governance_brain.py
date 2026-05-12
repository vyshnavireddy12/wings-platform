from typing import TypedDict, Annotated, List, Dict, Any, Union
import operator
from langgraph.graph import StateGraph, START, END
from schemas.models import GovernanceState, AnalysisResult, CostOptimizationRecommendation, SecurityFinding, ObservabilityEvent, IncidentReport, ActionPayload
from agents.cost_agent import cost_intelligence_node
from agents.security_agent import security_governance_node
from agents.observability_agent import observability_node
from agents.rca_agent import rca_intelligence_node
from agents.action_agent import action_agent_node
from db import db


def _strict_safety_gatekeeper_cost(recommendation: CostOptimizationRecommendation) -> bool:
    action = recommendation.action_type.lower()
    env = recommendation.environment.lower()
    if action == 'terminate' and env == 'production':
        return False
    return True

async def calculate_action_confidence(action_type: str, environment: str, resource_id: str) -> float:
    """
    Deterministic math for confidence routing with Institutional Memory.
    """
    try:
        rejection = await db.decision_memory.find_one({
            "resource_id": resource_id,
            "action_type": action_type,
            "approved": False
        })
        if rejection:
            print(f"[INSTITUTIONAL MEMORY] Overriding LLM. Human previously rejected {action_type} on {resource_id}.")
            return 0.0
    except Exception:
        pass

    base_scores = {
        "delete_snapshot": 95.0,
        "rightsize": 85.0,
        "block_s3_public_access": 98.0,
        "stop_ec2_instance": 60.0,
        "revoke_sg_rule": 50.0,
        "delete_ebs_volume": 50.0,
        "revoke_iam": 70.0
    }
    
    score = base_scores.get(action_type.lower(), 50.0)
    
    if environment.lower() == "production":
        score = min(score, 80.0) # Hard cap prod at 80%
        
    return score

def _strict_safety_gatekeeper_security(finding: SecurityFinding) -> bool:
    """
    Vetoes potentially destructive security "fixes" hallucinated by the LLM.
    """
    cmd = finding.remediation_command.lower()
    unsafe_keywords = ["drop table", "delete-db-instance", "rm -rf"]
    
    if any(keyword in cmd for keyword in unsafe_keywords):
        return False
    return True

async def vetting_node(state: GovernanceState) -> dict:
    """
    The Governance Brain node that aggregates outputs and applies strict vetting.
    """
    vetted = {}
    
    # Vet Cost Output strictly
    cost_recommendations = state.get("cost_recommendations", [])
    cost_safe = True
    for rec in cost_recommendations:
        # Normalize to Pydantic for the gatekeeper logic
        pydantic_rec = CostOptimizationRecommendation(**rec) if isinstance(rec, dict) else rec
        if not _strict_safety_gatekeeper_cost(pydantic_rec):
            cost_safe = False
            break
            
    vetted["cost"] = AnalysisResult(
        agent_name="Cost Intelligence",
        findings=cost_recommendations,
        is_safe=cost_safe
    ).model_dump()
    
    # Vet Security Output strictly
    security_findings = state.get("security_findings", [])
    sec_safe = True
    for finding in security_findings:
        pydantic_finding = SecurityFinding(**finding) if isinstance(finding, dict) else finding
        if not _strict_safety_gatekeeper_security(pydantic_finding):
            sec_safe = False
            break
            
    vetted["security"] = AnalysisResult(
        agent_name="Security Governance",
        findings=security_findings,
        is_safe=sec_safe
    ).model_dump()
    
    # Pass through Observability Output (read-only reasoning)
    vetted["observability"] = AnalysisResult(
        agent_name="Observability",
        findings=state.get("observability_events", []),
        is_safe=True
    ).model_dump()
    
    # Pass through RCA Output
    vetted["rca"] = AnalysisResult(
        agent_name="Root Cause Analysis",
        findings=state.get("rca_reports", []),
        is_safe=True
    ).model_dump()
    
    return {"vetted_outputs": vetted}

def build_governance_graph() -> StateGraph:
    """
    Builds the LangGraph orchestration pipeline with parallel execution.
    """
    graph_builder = StateGraph(GovernanceState)
    
    # Add Nodes
    graph_builder.add_node("cost", cost_intelligence_node)
    graph_builder.add_node("security", security_governance_node)
    graph_builder.add_node("observability", observability_node)
    graph_builder.add_node("rca", rca_intelligence_node)
    graph_builder.add_node("brain_vetting", vetting_node)
    graph_builder.add_node("action", action_agent_node)
    
    # Parallel Execution: Fan-out from START
    graph_builder.add_edge(START, "cost")
    graph_builder.add_edge(START, "security")
    graph_builder.add_edge(START, "observability")
    
    # Dependencies: RCA depends on Observability anomalies
    graph_builder.add_edge("observability", "rca")
    
    # Fan-in: All agents aggregate into the Brain Vetting node
    graph_builder.add_edge("cost", "brain_vetting")
    graph_builder.add_edge("security", "brain_vetting")
    graph_builder.add_edge("rca", "brain_vetting")
    
    # Final sequential steps
    graph_builder.add_edge("brain_vetting", "action")
    graph_builder.add_edge("action", END)
    
    return graph_builder.compile()
