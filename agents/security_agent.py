import json
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas.models import GovernanceState, SecurityAgentOutput
from aws.cloud_scanner import get_live_s3_data, get_live_iam_data

async def security_governance_node(state: GovernanceState) -> dict:
    """
    Security Governance Agent LangGraph Node.
    Analyzes AWS state for security vulnerabilities and calculates Composite Risk Score.
    """
    # Fetch Live Boto3 Data in Parallel
    import asyncio
    s3_task = asyncio.to_thread(get_live_s3_data)
    iam_task = asyncio.to_thread(get_live_iam_data)
    s3_data, iam_data = await asyncio.gather(s3_task, iam_task)
    
    prompt = f"""
    You are an expert AWS SecOps AI.
    Analyze the following AWS resources for security vulnerabilities.
    S3 Data: {json.dumps(s3_data, indent=2)}
    IAM Data: {json.dumps(iam_data, indent=2)}
    
    For each issue found (e.g., public read access, old access keys), calculate a Composite Risk Score (0-100).
    Use these exact weights:
    - Exposure: 30%
    - Sensitivity: 25%
    - Exploitability: 25%
    - Business Impact: 20%
    
    Return a strict JSON list of security findings. Provide a plain-English explanation and the exact AWS CLI or Boto3 remediation command to fix the issue.
    """
    
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0, max_retries=0)
    structured_llm = llm.with_structured_output(SecurityAgentOutput)
    
    try:
        result: SecurityAgentOutput = await structured_llm.ainvoke(prompt)
        findings = [f.model_dump() for f in result.findings]
    except Exception as e:
        print(f"[SECURITY AGENT] LLM Failed (likely quota or 404): {e}")
        findings = []
        
    return {"security_findings": findings}
