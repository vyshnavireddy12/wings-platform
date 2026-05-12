import json
import asyncio
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas.models import GovernanceState, CostOptimizationRecommendation, AnalysisResult, CostAgentOutput
from aws.cloud_scanner import get_live_ec2_data, get_live_ebs_data

async def cost_intelligence_node(state: GovernanceState) -> dict:
    """
    Cost Intelligence Agent LangGraph Node.
    Fetches live AWS data and uses Gemini 2.0 Flash to detect waste.
    """
    ec2_task = asyncio.to_thread(get_live_ec2_data)
    ebs_task = asyncio.to_thread(get_live_ebs_data)
    ec2_data, ebs_data = await asyncio.gather(ec2_task, ebs_task)
    
    prompt = f"""
    You are an expert AWS FinOps AI.
    Analyze the following AWS resources and identify any waste.
    EC2 Data: {json.dumps(ec2_data, indent=2)}
    EBS Data: {json.dumps(ebs_data, indent=2)}
    Return a strict JSON list of optimization recommendations.
    """
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, max_retries=0)
    structured_llm = llm.with_structured_output(CostAgentOutput)
    
    recommendations = []
    try:
        result: CostAgentOutput = await structured_llm.ainvoke(prompt)
        recommendations = [r.model_dump() for r in result.recommendations]
    except Exception as e:
        print(f"[COST AGENT] LLM Failed (Quota/404): {e}. Using heuristics...")
        
        # HEURISTIC FALLBACK
        for v in ebs_data.get("Volumes", []):
            if v.get("State") == "available":
                recommendations.append({
                    "resource_id": v.get("VolumeId"),
                    "resource_type": "EBS",
                    "action_type": "delete",
                    "environment": "production",
                    "reasoning": "HEURISTIC: Volume is unattached.",
                    "monthly_savings_usd": 12.50
                })
        
        for r in ec2_data.get("Reservations", []):
            for i in r.get("Instances", []):
                if i.get("State", {}).get("Name") == "stopped":
                    recommendations.append({
                        "resource_id": i.get("InstanceId"),
                        "resource_type": "EC2",
                        "action_type": "terminate",
                        "environment": "production",
                        "reasoning": "HEURISTIC: Instance is stopped.",
                        "monthly_savings_usd": 15.00
                    })
        
    return {"cost_recommendations": recommendations}
