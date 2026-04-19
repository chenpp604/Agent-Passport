from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import RevokedToken


settings = get_settings()


def create_passport(claims: dict, ttl_minutes: int) -> tuple[str, str, int]:
    now = datetime.now(timezone.utc)
    jti = str(uuid4())
    exp = now + timedelta(minutes=ttl_minutes)
    payload = {
        "iss": "agent-passport",
        "aud": "agent-gateway",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": jti,
        **claims,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, jti, int((exp - now).total_seconds())


def decode_passport(token: str, verify_exp: bool = True) -> dict:
    options = {"verify_exp": verify_exp, "verify_aud": True}
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        audience="agent-gateway",
        options=options,
    )


def is_token_revoked(db: Session, jti: str) -> bool:
    result = db.execute(select(RevokedToken).where(RevokedToken.jti == jti)).scalar_one_or_none()
    return result is not None


def verify_passport_or_raise(db: Session, token: str) -> dict:
    try:
        claims = decode_passport(token, verify_exp=True)
    except InvalidTokenError as exc:
        raise ValueError(f"invalid_token: {exc}") from exc

    jti = claims.get("jti")
    if not jti:
        raise ValueError("invalid_token: missing_jti")
    if is_token_revoked(db, jti):
        raise ValueError("invalid_token: revoked")
    return claims


def revoke_token(db: Session, token: str, reason: str) -> tuple[str, datetime]:
    claims = decode_passport(token, verify_exp=False)
    jti = claims.get("jti")
    exp_ts = claims.get("exp")
    if not jti or not exp_ts:
        raise ValueError("invalid_token: missing_jti_or_exp")
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
    if is_token_revoked(db, jti):
        return jti, expires_at

    db.add(RevokedToken(jti=jti, expires_at=expires_at, reason=reason))
    db.commit()
    return jti, expires_at
