from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .data_protection import detect_sensitive_content, mask_sensitive_content
from .database import Base, engine, get_db
from .guards import detect_prompt_injection, requires_high_risk_approval
from .models import Agent
from .policy_engine import PolicyEngine
from .schemas import (
    AgentCreate,
    AgentResponse,
    AgentStatusUpdate,
    AuditLogResponse,
    EvaluateRequest,
    EvaluateResponse,
    PassportIssueRequest,
    PassportIssueResponse,
    PassportRevokeRequest,
    PassportVerifyRequest,
    PassportVerifyResponse,
    ResourceAccessResponse,
)
from .security import create_passport, revoke_token, verify_passport_or_raise
from .services import build_request_id, build_trace_id, dashboard_summary, list_audit_logs, write_audit_log

settings = get_settings()


def _policy_file_path() -> str:
    path = Path(settings.policy_file)
    if path.is_absolute():
        return str(path)
    return str((Path(__file__).resolve().parents[1] / settings.policy_file).resolve())


policy_engine = PolicyEngine(_policy_file_path())


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    policy_engine.load()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "env": settings.app_env}


@app.post("/agents", response_model=AgentResponse)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db)):
    existing = db.execute(select(Agent).where(Agent.agent_id == payload.agent_id)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="agent_id already exists")
    agent = Agent(agent_id=payload.agent_id, owner=payload.owner, role=payload.role, status="active")
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return agent


@app.get("/agents/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.execute(select(Agent).where(Agent.agent_id == agent_id)).scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="agent not found")
    return agent


@app.patch("/agents/{agent_id}/status", response_model=AgentResponse)
def update_agent_status(agent_id: str, payload: AgentStatusUpdate, db: Session = Depends(get_db)):
    agent = db.execute(select(Agent).where(Agent.agent_id == agent_id)).scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="agent not found")
    agent.status = payload.status
    db.commit()
    db.refresh(agent)
    return agent


@app.post("/passport/issue", response_model=PassportIssueResponse)
def issue_passport(payload: PassportIssueRequest, db: Session = Depends(get_db)):
    agent = db.execute(select(Agent).where(Agent.agent_id == payload.agent_id)).scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="agent not found")
    if agent.status != "active":
        raise HTTPException(status_code=400, detail="agent not active")
    ttl = payload.ttl_minutes or settings.passport_default_ttl_minutes
    claims = {
        "sub": agent.agent_id,
        "role": agent.role,
        "status": agent.status,
        "scope": payload.scope,
        "tool_allowlist": payload.tool_allowlist,
        "data_domain": payload.data_domain,
        "risk_level": payload.risk_level,
    }
    token, jti, expires_in = create_passport(claims, ttl)
    return PassportIssueResponse(token=token, expires_in_seconds=expires_in, jti=jti)


@app.post("/passport/verify", response_model=PassportVerifyResponse)
def verify_passport(payload: PassportVerifyRequest, db: Session = Depends(get_db)):
    try:
        claims = verify_passport_or_raise(db, payload.token)
        return PassportVerifyResponse(valid=True, reason="ok", claims=claims)
    except ValueError as exc:
        return PassportVerifyResponse(valid=False, reason=str(exc), claims=None)


@app.post("/passport/revoke")
def revoke_passport(payload: PassportRevokeRequest, db: Session = Depends(get_db)):
    try:
        jti, expires_at = revoke_token(db, payload.token, payload.reason)
        return {"revoked": True, "jti": jti, "expires_at": expires_at.isoformat()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/policy/evaluate", response_model=EvaluateResponse)
def evaluate_policy(payload: EvaluateRequest, db: Session = Depends(get_db)):
    try:
        claims = verify_passport_or_raise(db, payload.token)
    except ValueError as exc:
        return EvaluateResponse(decision="deny", reason=str(exc), policy_id="TOKEN_INVALID")

    if requires_high_risk_approval(payload.action, payload.tool_risk) and not payload.approval_flag:
        return EvaluateResponse(
            decision="deny",
            reason="high_risk_tool_requires_approval",
            policy_id="HIGH_RISK_APPROVAL_REQUIRED",
        )

    is_injection, injection_reason = detect_prompt_injection(payload.prompt_text)
    if payload.action == "tool.invoke" and is_injection:
        return EvaluateResponse(
            decision="deny",
            reason=injection_reason,
            policy_id="PROMPT_INJECTION_BLOCKED",
        )

    context = {
        "approval_flag": payload.approval_flag,
        "masking_enabled": payload.masking_enabled,
        "tool": payload.resource.tool,
        "passport_valid": True,
    }
    decision, reason, policy_id = policy_engine.evaluate(
        claims=claims,
        action=payload.action,
        resource=payload.resource.model_dump(),
        context=context,
    )
    return EvaluateResponse(decision=decision, reason=reason, policy_id=policy_id)


@app.post("/resource/access", response_model=ResourceAccessResponse)
def access_resource(payload: EvaluateRequest, db: Session = Depends(get_db)):
    trace_id = build_trace_id()
    request_id = build_request_id()
    try:
        claims = verify_passport_or_raise(db, payload.token)
        passport_valid = True
    except ValueError as exc:
        claims = {"sub": "unknown"}
        passport_valid = False
        decision, reason, policy_id = "deny", str(exc), "TOKEN_INVALID"
        write_audit_log(
            db,
            trace_id=trace_id,
            request_id=request_id,
            agent_id=claims["sub"],
            action=payload.action,
            resource=f"{payload.resource.domain}:{payload.resource.classification}",
            decision=decision,
            reason=reason,
            policy_id=policy_id,
            metadata=payload.model_dump(),
        )
        return ResourceAccessResponse(decision=decision, reason=reason, policy_id=policy_id, trace_id=trace_id, data=None)

    if requires_high_risk_approval(payload.action, payload.tool_risk) and not payload.approval_flag:
        decision, reason, policy_id = "deny", "high_risk_tool_requires_approval", "HIGH_RISK_APPROVAL_REQUIRED"
        write_audit_log(
            db,
            trace_id=trace_id,
            request_id=request_id,
            agent_id=claims["sub"],
            action=payload.action,
            resource=f"{payload.resource.domain}:{payload.resource.classification}",
            decision=decision,
            reason=reason,
            policy_id=policy_id,
            metadata={"tool": payload.resource.tool, "tool_risk": payload.tool_risk},
        )
        return ResourceAccessResponse(decision=decision, reason=reason, policy_id=policy_id, trace_id=trace_id, data=None)

    is_injection, injection_reason = detect_prompt_injection(payload.prompt_text)
    if payload.action == "tool.invoke" and is_injection:
        decision, reason, policy_id = "deny", injection_reason, "PROMPT_INJECTION_BLOCKED"
        write_audit_log(
            db,
            trace_id=trace_id,
            request_id=request_id,
            agent_id=claims["sub"],
            action=payload.action,
            resource=f"{payload.resource.domain}:{payload.resource.classification}",
            decision=decision,
            reason=reason,
            policy_id=policy_id,
            metadata={"prompt_text": payload.prompt_text, "tool": payload.resource.tool},
        )
        return ResourceAccessResponse(decision=decision, reason=reason, policy_id=policy_id, trace_id=trace_id, data=None)

    context = {
        "approval_flag": payload.approval_flag,
        "masking_enabled": payload.masking_enabled,
        "tool": payload.resource.tool,
        "passport_valid": passport_valid,
    }
    decision, reason, policy_id = policy_engine.evaluate(
        claims=claims,
        action=payload.action,
        resource=payload.resource.model_dump(),
        context=context,
    )
    resource_key = f"{payload.resource.domain}:{payload.resource.classification}"
    data = None
    if decision == "allow":
        raw_content = payload.simulated_content or "sample-data"
        sensitive_detected, tags = detect_sensitive_content(raw_content)
        if sensitive_detected and not payload.masking_enabled:
            decision, reason, policy_id = "deny", "sensitive_content_requires_masking", "MASKING_REQUIRED"
            write_audit_log(
                db,
                trace_id=trace_id,
                request_id=request_id,
                agent_id=claims["sub"],
                action=payload.action,
                resource=resource_key,
                decision=decision,
                reason=reason,
                policy_id=policy_id,
                metadata={"tags": tags},
            )
            return ResourceAccessResponse(
                decision=decision,
                reason=reason,
                policy_id=policy_id,
                trace_id=trace_id,
                data=None,
            )

        safe_content = mask_sensitive_content(raw_content) if sensitive_detected and payload.masking_enabled else raw_content
        data = {
            "result": "access granted",
            "domain": payload.resource.domain,
            "classification": payload.resource.classification,
            "content": safe_content,
            "sensitive_tags": tags if sensitive_detected else [],
        }
    write_audit_log(
        db,
        trace_id=trace_id,
        request_id=request_id,
        agent_id=claims["sub"],
        action=payload.action,
        resource=resource_key,
        decision=decision,
        reason=reason,
        policy_id=policy_id,
        metadata={"tool": payload.resource.tool, "masking_enabled": payload.masking_enabled},
    )
    return ResourceAccessResponse(decision=decision, reason=reason, policy_id=policy_id, trace_id=trace_id, data=data)


@app.get("/audit/logs", response_model=list[AuditLogResponse])
def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    trace_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return list_audit_logs(db, limit=limit, trace_id=trace_id)


@app.get("/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    return dashboard_summary(db)
