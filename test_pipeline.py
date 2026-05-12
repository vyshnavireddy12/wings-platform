import asyncio
print("--- TEST PIPELINE START ---")
import json
from dotenv import load_dotenv
load_dotenv()
from agents.governance_brain import build_governance_graph
from schemas.models import GovernanceState

async def main():
    print("Initializing Governance Brain LangGraph pipeline...")
    
    # Initialize the graph
    app = build_governance_graph()
    
    # Create the initial state
    initial_state = {
        "account_id": "781860574147",
        "region": "ap-south-1",
        "cost_recommendations": [],
        "security_findings": [],
        "observability_events": [],
        "rca_reports": [],
        "actions": [],
        "vetted_outputs": {}
    }
    
    print("Executing pipeline...")
    print("Note: This requires the GEMINI_API_KEY environment variable to be set.")
    print("Calling Gemini 2.5 Flash via LangGraph...\n")
    
    try:
        # We pass the state as a dictionary
        state_dict = initial_state
        final_state = await app.ainvoke(state_dict)
        
        print("=== PIPELINE EXECUTION COMPLETE ===\n")
        
        vetted = final_state.get("vetted_outputs", {})
        
        # Print Cost Agent Output
        cost_output = vetted.get("cost")
        if cost_output:
            print("[ Cost Intelligence Agent ]")
            print(f"Gatekeeper Safe: {cost_output.get('is_safe')}")
            print(f"Findings Count: {len(cost_output.get('findings', []))}")
            for i, rec in enumerate(cost_output.get('findings', []), 1):
                # Ensure it's a dict or Pydantic model for printing
                rec_dict = rec if isinstance(rec, dict) else rec.model_dump()
                print(f"  {i}. {rec_dict.get('action_type', 'N/A').upper()} -> {rec_dict.get('resource_id')} (Env: {rec_dict.get('environment')})")
                print(f"     Reasoning: {rec_dict.get('reasoning')}")
                print(f"     Savings: ${rec_dict.get('monthly_savings_usd')}/mo\n")
        
        # Print Security Output
        sec_output = vetted.get("security")
        if sec_output:
            print("[ Security Governance Agent ]")
            print(f"Gatekeeper Safe: {sec_output.get('is_safe')}")
            print(f"Findings Count: {len(sec_output.get('findings', []))}")
            for i, rec in enumerate(sec_output.get('findings', []), 1):
                rec_dict = rec if isinstance(rec, dict) else rec.model_dump()
                print(f"  {i}. Risk Score {rec_dict.get('composite_risk_score', 'N/A')}/100 -> {rec_dict.get('resource_id')}")
                print(f"     Explanation: {rec_dict.get('explanation')}")
                print(f"     Remediation: {rec_dict.get('remediation_command')}\n")
        
        # Print Observability Output
        obs_output = vetted.get("observability")
        if obs_output:
            print("[ Observability Agent ]")
            print(f"Gatekeeper Safe: {obs_output.get('is_safe')}")
            print(f"Events Count: {len(obs_output.get('findings', []))}")
            for i, rec in enumerate(obs_output.get('findings', []), 1):
                rec_dict = rec if isinstance(rec, dict) else rec.model_dump()
                print(f"  {i}. [{rec_dict.get('urgency', 'N/A')}] {rec_dict.get('anomaly_type')} -> {rec_dict.get('resource_id')}")
                print(f"     Severity: {rec_dict.get('severity_score', 'N/A')}/10")
                print(f"     Explanation: {rec_dict.get('plain_english')}")
                print(f"     Recommended Action: {rec_dict.get('recommended_action')}\n")
        
        # Print RCA Output
        rca_output = vetted.get("rca")
        if rca_output:
            print("[ Root Cause Analysis Agent ]")
            print(f"Gatekeeper Safe: {rca_output.get('is_safe')}")
            print(f"Reports Count: {len(rca_output.get('findings', []))}")
            for i, rec in enumerate(rca_output.get('findings', []), 1):
                rec_dict = rec if isinstance(rec, dict) else rec.model_dump()
                print(f"  {i}. Incident: {rec_dict.get('incident_id')}")
                print(f"     Root Cause: {rec_dict.get('root_cause_summary')}")
                
                explanations = rec_dict.get('audience_explanations', {})
                if not isinstance(explanations, dict):
                    explanations = explanations.model_dump() if hasattr(explanations, 'model_dump') else {}
                
                print(f"     --- Audience Explanations ---")
                print(f"     [CEO]: {explanations.get('ceo')}")
                print(f"     [Manager]: {explanations.get('manager')}")
                print(f"     [Engineer]: {explanations.get('engineer')}\n")
                
        # Print Action Output
        actions = final_state.get("actions", [])
        if actions:
            print("[ Autonomous Action Agent ]")
            print(f"Actions Evaluated: {len(actions)}")
            for i, rec in enumerate(actions, 1):
                rec_dict = rec if isinstance(rec, dict) else rec.model_dump()
                print(f"  {i}. Target: {rec_dict.get('resource_id')}")
                print(f"     Command: {rec_dict.get('command')}")
                print(f"     Confidence: {rec_dict.get('confidence_score')}% (Tier {rec_dict.get('tier')})")
                print(f"     Status: {rec_dict.get('status')}\n")
                
    except Exception as e:
        print(f"Pipeline execution failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
