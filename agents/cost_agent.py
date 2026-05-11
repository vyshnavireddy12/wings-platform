import json
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas.models import GovernanceState, CostOptimizationRecommendation, AnalysisResult, CostAgentOutput
from aws.cloud_scanner import get_live_ec2_data, get_live_ebs_data

async def cost_intelligence_node(state: GovernanceState) -> dict:
    """
    Cost Intelligence Agent LangGraph Node.
    Fetches live AWS data and uses Gemini 2.5 Flash to detect waste via strict structured output.
    """
    # 1. Fetch Live Boto3 Data in Parallel
    import asyncio
    ec2_task = asyncio.to_thread(get_live_ec2_data)
    ebs_task = asyncio.to_thread(get_live_ebs_data)
    ec2_data, ebs_data = await asyncio.gather(ec2_task, ebs_task)
    
    prompt = f"""
    You are an expert AWS FinOps AI.
    Analyze the following AWS resources and identify any waste.
    For example:
    - EC2 instances with very low CPUUtilization (<5%) for over 7 days should be terminated or rightsized.
    - EBS volumes that are 'available' (detached) for over 30 days should be deleted.
    
    EC2 Data: {json.dumps(ec2_data, indent=2)}
    EBS Data: {json.dumps(ebs_data, indent=2)}
    
    Return a strict JSON list of optimization recommendations. Ensure you correctly extract the 'environment' from the resource tags, and categorize the 'action_type' exactly (e.g., 'terminate', 'delete').
    """
    
    # Initialize the LLM (temperature=0 for deterministic extraction)
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0, max_retries=0)
    
    # Enforce strict Pydantic parsing
    structured_llm = llm.with_structured_output(CostAgentOutput)
    
    try:
        result: CostAgentOutput = await structured_llm.ainvoke(prompt)
        recommendations = [r.model_dump() for r in result.recommendations]
    except Exception as e:
        print(f"[COST AGENT] LLM Failed: {e}")
        recommendations = []
        
    return {"cost_recommendations": recommendations}
