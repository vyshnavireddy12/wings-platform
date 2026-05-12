import json
import asyncio
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas.models import GovernanceState, SecurityAgentOutput
from aws.cloud_scanner import get_live_s3_data, get_live_iam_data, get_live_sg_data

async def security_governance_node(state: GovernanceState) -> dict:
    """
    Security Governance Agent LangGraph Node.
    Analyzes AWS state for security vulnerabilities based on live telemetry.
    """
    s3_task = asyncio.to_thread(get_live_s3_data)
    iam_task = asyncio.to_thread(get_live_iam_data)
    sg_task = asyncio.to_thread(get_live_sg_data)
    s3_data, iam_data, sg_data = await asyncio.gather(s3_task, iam_task, sg_task)
    
    prompt = f"""
    You are an expert AWS SecOps AI.
    S3 Data: {json.dumps(s3_data, indent=2)}
    IAM Data: {json.dumps(iam_data, indent=2)}
    Security Group Data: {json.dumps(sg_data, indent=2)}
    Return a strict JSON list of security findings.
    """
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, max_retries=0)
    structured_llm = llm.with_structured_output(SecurityAgentOutput)
    
    findings = []
    try:
        result: SecurityAgentOutput = await structured_llm.ainvoke(prompt)
        findings = [f.model_dump() for f in result.findings]
    except Exception as e:
        print(f"[SECURITY AGENT] LLM Failed (Quota/404): {e}. Using heuristics...")
        
        # HEURISTIC FALLBACK
        for sg in sg_data.get("SecurityGroups", []):
            for perm in sg.get("IpPermissions", []):
                for range_ip in perm.get("IpRanges", []):
                    if range_ip.get("CidrIp") == "0.0.0.0/0":
                        port = perm.get("ToPort", "All")
                        findings.append({
                            "resource_id": sg.get("GroupId"),
                            "composite_risk_score": 85,
                            "explanation": f"HEURISTIC: SG {sg.get('GroupName')} allows unrestricted access on port {port}.",
                            "remediation_command": f"aws ec2 revoke-security-group-ingress --group-id {sg.get('GroupId')} --protocol {perm.get('IpProtocol')} --port {port} --cidr 0.0.0.0/0"
                        })

        for bucket in s3_data.get("Buckets", []):
            if not bucket.get("PublicAccessBlockEnabled"):
                 findings.append({
                    "resource_id": bucket.get("Name"),
                    "composite_risk_score": 70,
                    "explanation": f"HEURISTIC: S3 bucket {bucket.get('Name')} might be public.",
                    "remediation_command": f"aws s3api put-public-access-block --bucket {bucket.get('Name')} --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
                })

    return {"security_findings": findings}
