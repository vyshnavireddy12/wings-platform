import json
# pyrefly: ignore [missing-import]
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas.models import GovernanceState, RcaAgentOutput
from aws.cloud_scanner import get_live_system_events

async def rca_intelligence_node(state: GovernanceState) -> dict:
    """
    RCA Agent LangGraph Node.
    Only triggers if there is a critical Observability anomaly (severity > 7.0).
    """
    # Handle both dicts and Pydantic objects for robustness
    def get_score(evt):
        return evt.severity_score if hasattr(evt, 'severity_score') else evt.get('severity_score', 0)
        
    critical_events = [evt for evt in state.get('observability_events', []) if get_score(evt) > 7.0]
    
    if not critical_events:
        return {"rca_reports": []}
    
    system_logs = get_live_system_events()
    
    prompt = f"""
    You are an expert Senior SRE.
    A critical infrastructure anomaly has just occurred.
    
    Observability Anomaly:
    {json.dumps(critical_events, indent=2)}
    
    Recent System Logs (5-minute lookback):
    {json.dumps(system_logs, indent=2)}
    
    Your task:
    1. Identify the root cause strictly using the provided logs and anomaly data. Do NOT hallucinate events.
    2. Map the chronological causal chain.
    3. Determine the blast radius (impact assessment).
    4. Provide immediate fixes.
    5. Generate 3 distinct explanations tailored for: the on-call engineer, the manager, and the CEO.
    
    Return the analysis as a strictly typed list of IncidentReports.
    """
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, max_retries=0)
    structured_llm = llm.with_structured_output(RcaAgentOutput)
    
    try:
        result: RcaAgentOutput = await structured_llm.ainvoke(prompt)
        reports = [r.model_dump() for r in result.reports]
    except Exception as e:
        print(f"[RCA AGENT] LLM Failed: {e}")
        reports = []
        
    return {"rca_reports": reports}
