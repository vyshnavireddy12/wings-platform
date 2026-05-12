export interface SecurityFinding {
  resource_id: string;
  composite_risk_score: number;
  explanation: string;
  remediation_command: string;
}

export interface CostOptimizationRecommendation {
  resource_id: string;
  resource_type: string;
  action_type: string;
  environment: string;
  reasoning: string;
  monthly_savings_usd: number;
}

export interface ObservabilityEvent {
  resource_id: string;
  anomaly_type: string;
  severity_score: number;
  baseline_value: number;
  current_value: number;
  duration_minutes: number;
  correlated_signals: string[];
  plain_english: string;
  urgency: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  recommended_action: string;
}

export interface AudienceExplanations {
  engineer: string;
  manager: string;
  ceo: string;
}

export interface IncidentReport {
  incident_id: string;
  causal_chain: string[];
  root_cause_summary: string;
  impact_assessment: string;
  immediate_fix: string;
  audience_explanations: AudienceExplanations;
}

export interface ActionPayload {
  action_id: string;
  resource_id: string;
  action_type: string;
  command: string;
  confidence_score: number;
  tier: number;
  status: 'PENDING' | 'EXECUTED' | 'ROLLBACK' | 'PENDING_HUMAN_APPROVAL' | 'REJECTED' | 'FAILED';
  reasoning: string;
}

export interface AnalysisResult<T> {
  agent_name: string;
  findings: T[];
  is_safe: boolean;
  raw_response: string;
}

export interface ResourceSummary {
  resource_id: string;
  resource_type: string;
  state: string;
  metadata: Record<string, any>;
}

export interface ScanResponse {
  account_id: string;
  region: string;
  vetted_outputs: {
    cost?: AnalysisResult<CostOptimizationRecommendation>;
    security?: AnalysisResult<SecurityFinding>;
    observability?: AnalysisResult<ObservabilityEvent>;
    rca?: AnalysisResult<IncidentReport>;
  };
  actions?: ActionPayload[];
  resource_inventory?: ResourceSummary[];
  global_metrics?: Record<string, any>;
  cost_history?: { month: string; spend: number; savings: number }[];
}

// Live API Interactions
export const scanInfrastructure = async (accountId: string, region: string = "us-east-1", environments: string[] = ["production", "staging", "development"]) => {
  const response = await fetch("http://localhost:8000/api/v1/governance/scan", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ account_id: accountId, region, environments })
  });
  if (!response.ok) {
    throw new Error(`Failed to scan infrastructure: ${response.statusText}`);
  }
  return await response.json();
};

export const approveAction = async (actionId: string, resourceId: string, actionType: string, approved: boolean) => {
  const response = await fetch("http://localhost:8000/api/v1/governance/approve", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ action_id: actionId, resource_id: resourceId, action_type: actionType, approved })
  });
  if (!response.ok) {
    throw new Error(`Failed to submit approval: ${response.statusText}`);
  }
  return await response.json();
};

export const rollbackAction = async (actionId: string, resourceId: string, actionType: string) => {
  const response = await fetch("http://localhost:8000/api/v1/governance/rollback", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ action_id: actionId, resource_id: resourceId, action_type: actionType, approved: false })
  });
  if (!response.ok) {
    throw new Error(`Failed to rollback: ${response.statusText}`);
  }
  return await response.json();
};

export const getIdentity = async () => {
  const response = await fetch("http://localhost:8000/api/v1/governance/me");
  if (!response.ok) {
    throw new Error(`Failed to fetch identity: ${response.statusText}`);
  }
  return await response.json();
};
