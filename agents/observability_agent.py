import math
import statistics
import json
import numpy as np
from langchain_google_genai import ChatGoogleGenerativeAI
from schemas.models import GovernanceState, ObservabilityEvent, AnalysisResult, ObservabilityAgentOutput
from aws.cloud_scanner import get_live_timeseries_data

class TimeSeriesMathEngine:
    """
    High-performance 3-Tier non-LLM math engine.
    Calculates anomalies directly on raw arrays.
    """
    @staticmethod
    def check_tier_1_zscore(baseline: list, current: list) -> dict:
        """Tier 1: Statistical Anomaly (Z-Score)"""
        mean = statistics.mean(baseline)
        stdev = statistics.stdev(baseline) if len(baseline) > 1 else 1.0
        if stdev == 0: stdev = 1.0
        
        recent_val = current[-1]
        z_score = abs(recent_val - mean) / stdev
        
        if z_score > 2.5:
            return {"triggered": True, "z_score": z_score, "mean": mean, "current": recent_val}
        return {"triggered": False}

    @staticmethod
    def check_tier_2_pattern_break(baseline: list, current: list) -> dict:
        """Tier 2: Structural Break (Variance Drift)"""
        base_var = statistics.variance(baseline) if len(baseline) > 1 else 1.0
        curr_var = statistics.variance(current[-10:]) if len(current) >= 10 else 1.0
        
        if base_var > 0 and (curr_var / base_var > 5.0): # Massive variance explosion
            return {"triggered": True, "variance_ratio": curr_var / base_var}
        return {"triggered": False}

    @staticmethod
    def check_tier_3_correlation(metric1_base: list, metric1_curr: list, metric2_base: list, metric2_curr: list) -> dict:
        """Tier 3: Cross-Metric Correlation Break"""
        # Simplistic correlation check: If metric1 spikes but metric2 drops, it's a break.
        m1_mean = statistics.mean(metric1_base)
        m2_mean = statistics.mean(metric2_base)
        
        if metric1_curr[-1] > (m1_mean * 3) and metric2_curr[-1] < (m2_mean * 0.1):
            return {"triggered": True, "details": "Metric 1 spiked while Metric 2 dropped to near zero."}
        return {"triggered": False}

    def analyze_resource(self, data: dict) -> list:
        anomalies = []
        baseline_cpu = data.get("baseline", {}).get("cpu_utilization", [])
        curr_cpu = data.get("live_ticks", {}).get("cpu_utilization", [])
        baseline_net = data.get("baseline", {}).get("network_out", [])
        curr_net = data.get("live_ticks", {}).get("network_out", [])
        
        if not baseline_cpu or not curr_cpu: return anomalies
        
        t1 = self.check_tier_1_zscore(baseline_cpu, curr_cpu)
        if t1["triggered"]:
            anomalies.append({"type": "Tier 1: Z-Score Spike", "details": t1})
            
        t2 = self.check_tier_2_pattern_break(baseline_cpu, curr_cpu)
        if t2["triggered"]:
            anomalies.append({"type": "Tier 2: Variance Drift", "details": t2})
            
        if baseline_net and curr_net:
            t3 = self.check_tier_3_correlation(baseline_cpu, curr_cpu, baseline_net, curr_net)
            if t3["triggered"]:
                anomalies.append({"type": "Tier 3: Correlation Break", "details": t3})
                
        return anomalies

async def observability_node(state: GovernanceState) -> dict:
    """
    Observability LangGraph Node.
    Runs the Math Engine. Only calls the LLM if math thresholds are breached.
    """
    # 1. Ingest telemetry from Boto3 CloudWatch
    timeseries_payload = get_live_timeseries_data()
    
    engine = TimeSeriesMathEngine()
    
    math_anomalies = {}
    for resource_id, data in timeseries_payload.items():
        anomalies = engine.analyze_resource(data)
        if anomalies:
            math_anomalies[resource_id] = anomalies
            
    # If the math engine found nothing, skip the LLM entirely! (Low Latency Mandate)
    if not math_anomalies:
        return {"observability_events": []}
        
    # If math anomalies exist, ask LLM to reason about them
    prompt = f"""
    You are an expert AWS SRE AI.
    Our deterministic math engine detected the following severe time-series anomalies:
    {json.dumps(math_anomalies, indent=2)}
    
    Analyze these mathematical triggers. For example, a CPU spike with zero network out likely indicates a deadlocked process, not traffic.
    Output a strict JSON list of ObservabilityEvents.
    """
    
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, max_retries=0)
    structured_llm = llm.with_structured_output(ObservabilityAgentOutput)
    
    try:
        result: ObservabilityAgentOutput = await structured_llm.ainvoke(prompt)
        events = [e.model_dump() for e in result.events]
    except Exception as e:
        print(f"[OBSERVABILITY AGENT] LLM Failed: {e}")
        events = []
        
    return {"observability_events": events}
