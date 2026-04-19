from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    agent_id: str = Field(min_length=3, max_length=64)
    owner: str = Field(min_length=1, max_length=128)
    role: str = Field(pattern="^(reader|operator|admin)$")


class AgentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(active|suspended|revoked)$")


class AgentResponse(BaseModel):
    agent_id: str
    owner: str
    role: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PassportIssueRequest(BaseModel):
    agent_id: str
    scope: list[str]
    tool_allowlist: list[str] = []
    data_domain: list[str]
    risk_level: str = Field(default="low", pattern="^(low|medium|high)$")
    ttl_minutes: Optional[int] = Field(default=None, ge=1, le=30)


class PassportIssueResponse(BaseModel):
    token: str
    expires_in_seconds: int
    jti: str


class PassportVerifyRequest(BaseModel):
    token: str


class PassportVerifyResponse(BaseModel):
    valid: bool
    reason: str
    claims: Optional[dict[str, Any]] = None


class PassportRevokeRequest(BaseModel):
    token: str
    reason: str = "manual_revoke"


class ResourcePayload(BaseModel):
    domain: str
    classification: str
    tool: Optional[str] = None
    contains_sensitive_fields: bool = False


class EvaluateRequest(BaseModel):
    token: str
    action: str
    resource: ResourcePayload
    approval_flag: bool = False
    masking_enabled: bool = True
    prompt_text: str = ""
    tool_risk: str = Field(default="low", pattern="^(low|medium|high)$")
    simulated_content: str = ""


class EvaluateResponse(BaseModel):
    decision: str
    reason: str
    policy_id: str


class ResourceAccessResponse(BaseModel):
    decision: str
    reason: str
    policy_id: str
    trace_id: str
    data: Optional[dict[str, Any]] = None


class AuditLogResponse(BaseModel):
    trace_id: str
    request_id: str
    agent_id: str
    action: str
    resource: str
    decision: str
    reason: str
    policy_id: str
    created_at: datetime

    model_config = {"from_attributes": True}
