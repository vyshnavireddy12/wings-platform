from pydantic import BaseModel, Field
from typing import List, Dict, Any, Annotated, Union, TypedDict, Literal, Optional
import operator
from enum import Enum

class SecurityFinding(BaseModel):
    resource_id: str = Field(..., description="Exact resource ID")
    composite_risk_score: int = Field(..., ge=0, le=100, description="Calculated composite risk score (0-100) using Exposure (30%), Sensitivity (25%), Exploitability (25%), Business Impact (20%)")
    explanation: str = Field(..., description="Plain-English description of the issue")
    remediation_command: str = Field(..., description="Specific AWS CLI or Boto3 action to fix it")

class SecurityAgentOutput(BaseModel):
    findings: List[SecurityFinding] = Field(..., description="List of security findings")

class CostOptimizationRecommendation(BaseModel):
    resource_id: str = Field(..., description="The ID of the AWS resource")
    resource_type: str = Field(..., description="E.g., EC2, EBS")
    action_type: str = Field(..., description="E.g., terminate, rightsize, delete")
    environment: str = Field(..., description="E.g., production, staging, development")
    reasoning: str = Field(..., description="Explanation of why this is recommended")
    monthly_savings_usd: float = Field(..., description="Estimated monthly savings in USD")

class CostAgentOutput(BaseModel):
    recommendations: List[CostOptimizationRecommendation] = Field(..., description="List of cost optimization recommendations")

class UrgencyEnum(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class ObservabilityEvent(BaseModel):
    resource_id: str
    anomaly_type: str = Field(..., description="E.g., Tier 1 Spike, Tier 3 Correlation Break")
    severity_score: float = Field(..., ge=0, le=10)
    baseline_value: float
    current_value: float
    duration_minutes: float
    correlated_signals: List[str]
    plain_english: str = Field(..., description="LLM's explanation of the event")
    urgency: UrgencyEnum
    recommended_action: str

class ObservabilityAgentOutput(BaseModel):
    events: List[ObservabilityEvent]

class AudienceExplanations(BaseModel):
    engineer: str = Field(..., description="Technical explanation with exact metrics and remediation commands")
    manager: str = Field(..., description="Summary, users affected, and fix status")
    ceo: str = Field(..., description="1-2 sentences, non-technical, focusing on business impact and resolution time")

class IncidentReport(BaseModel):
    incident_id: str
    causal_chain: List[str] = Field(..., description="Ordered list of chronological events strictly mapped from provided logs")
    root_cause_summary: str
    impact_assessment: str
    immediate_fix: str
    audience_explanations: AudienceExplanations

class RcaAgentOutput(BaseModel):
    reports: List[IncidentReport]

class ActionPayload(BaseModel):
    action_id: str
    resource_id: str
    action_type: Literal["REVOKE_SG_RULE", "DELETE_EBS_VOLUME", "BLOCK_S3_PUBLIC_ACCESS", "STOP_EC2_INSTANCE", "DEACTIVATE_IAM_KEY", "revoke_iam", "delete_snapshot", "rightsize", "terminate", "delete", "unknown"] = Field(..., description="The specific type of action to execute.")
    command: str
    confidence_score: float = Field(..., ge=0, le=100)
    tier: int = Field(..., ge=1, le=3)
    status: str = Field(default="PENDING", description="PENDING, EXECUTED, ROLLBACK, PENDING_HUMAN_APPROVAL, FAILED")
    reasoning: str
    
    # Advanced Action Parameters
    sg_protocol: Optional[str] = Field(None, description="The network protocol (tcp, udp, icmp) for security group rule revocation")
    sg_port: Optional[int] = Field(None, description="The specific port number for security group rule revocation")
    sg_cidr: Optional[str] = Field(None, description="The CIDR block (e.g., 0.0.0.0/0) to be revoked from the security group")

class AnalysisResult(BaseModel):
    agent_name: str
    findings: List[Any] = []
    is_safe: bool = True
    raw_response: str = ""

import operator
from typing import Annotated, List, Dict, Any, Union

class GovernanceState(TypedDict):
    """
    State representing the LangGraph state for the governance agents.
    Uses operator.add for list fields to allow parallel accumulation.
    """
    account_id: str
    region: str
    cost_recommendations: Annotated[List[Dict[str, Any]], operator.add]
    security_findings: Annotated[List[Dict[str, Any]], operator.add]
    observability_events: Annotated[List[Dict[str, Any]], operator.add]
    rca_reports: Annotated[List[Dict[str, Any]], operator.add]
    actions: Annotated[List[Dict[str, Any]], operator.add]
    vetted_outputs: Dict[str, Any]

class ScanRequest(BaseModel):
    account_id: str = Field(..., description="Target AWS Account ID")
    region: str = Field(default="us-east-1", description="AWS Region")
    environments: List[str] = Field(default=["production", "staging", "development"])

class CostHistoryPoint(BaseModel):
    month: str
    spend: float
    savings: float

class ResourceSummary(BaseModel):
    resource_id: str
    resource_type: str
    state: str
    metadata: Dict[str, Any] = {}

class ScanResponse(BaseModel):
    account_id: str
    region: str
    vetted_outputs: Dict[str, AnalysisResult]
    actions: List[ActionPayload] = []
    cost_history: List[CostHistoryPoint] = []
    resource_inventory: List[ResourceSummary] = []
    global_metrics: Dict[str, Any] = {}
