import json
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from .models import AuditLog


def build_trace_id() -> str:
    return str(uuid4())


def build_request_id() -> str:
    return str(uuid4())


def write_audit_log(
    db: Session,
    *,
    trace_id: str,
    request_id: str,
    agent_id: str,
    action: str,
    resource: str,
    decision: str,
    reason: str,
    policy_id: str,
    metadata: Optional[dict] = None,
) -> None:
    record = AuditLog(
        trace_id=trace_id,
        request_id=request_id,
        agent_id=agent_id,
        action=action,
        resource=resource,
        decision=decision,
        reason=reason,
        policy_id=policy_id,
        metadata_json=json.dumps(metadata or {}, ensure_ascii=True),
        created_at=datetime.now(timezone.utc),
    )
    db.add(record)
    db.commit()


def list_audit_logs(db: Session, limit: int = 50, trace_id: Optional[str] = None) -> list[AuditLog]:
    query = select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)
    if trace_id:
        query = select(AuditLog).where(AuditLog.trace_id == trace_id).order_by(desc(AuditLog.created_at)).limit(limit)
    return list(db.execute(query).scalars().all())


def dashboard_summary(db: Session) -> dict:
    total = db.execute(select(func.count()).select_from(AuditLog)).scalar_one()
    allow_count = db.execute(select(func.count()).select_from(AuditLog).where(AuditLog.decision == "allow")).scalar_one()
    deny_count = db.execute(select(func.count()).select_from(AuditLog).where(AuditLog.decision == "deny")).scalar_one()
    top_policies = db.execute(
        select(AuditLog.policy_id, func.count().label("cnt"))
        .group_by(AuditLog.policy_id)
        .order_by(desc("cnt"))
        .limit(5)
    ).all()
    latest = db.execute(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(5)).scalars().all()
    return {
        "total_events": total,
        "allow_count": allow_count,
        "deny_count": deny_count,
        "deny_rate": (float(deny_count) / float(total)) if total else 0.0,
        "top_policies": [{"policy_id": row[0], "count": row[1]} for row in top_policies],
        "latest_events": [
            {
                "trace_id": item.trace_id,
                "agent_id": item.agent_id,
                "decision": item.decision,
                "policy_id": item.policy_id,
                "reason": item.reason,
                "created_at": item.created_at.isoformat(),
            }
            for item in latest
        ],
    }
