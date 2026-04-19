#!/usr/bin/env python3
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient


def assert_ok(condition: bool, message: str):
    if not condition:
        raise AssertionError(message)


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    backend = root / "backend"
    sys.path.insert(0, str(backend))

    db_file = backend / "week4_stability.db"
    if db_file.exists():
        db_file.unlink()

    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["POLICY_FILE"] = str(backend / "policies" / "policy_v1.yaml")
    os.environ["JWT_SECRET"] = "week4-stability-secret"

    from app.main import app

    with TestClient(app) as client:
        # 1. Basic health
        r = client.get("/health")
        assert_ok(r.status_code == 200, "health check failed")

        # 2. Create and issue
        r = client.post("/agents", json={"agent_id": "stability_reader", "owner": "qa-team", "role": "reader"})
        assert_ok(r.status_code == 200, "create agent failed")
        r = client.post(
            "/passport/issue",
            json={
                "agent_id": "stability_reader",
                "scope": ["kb.read", "tool.invoke"],
                "tool_allowlist": ["search_api"],
                "data_domain": ["project_a"],
                "risk_level": "low",
            },
        )
        assert_ok(r.status_code == 200, "issue token failed")
        token = r.json()["token"]

        # 3. Invalid token should deny
        r = client.post(
            "/resource/access",
            json={
                "token": token + "tampered",
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "public"},
            },
        )
        assert_ok(r.status_code == 200 and r.json()["decision"] == "deny", "tampered token not denied")

        # 4. Revoked token should deny
        r = client.post("/passport/revoke", json={"token": token, "reason": "stability_test"})
        assert_ok(r.status_code == 200, "revoke failed")
        r = client.post(
            "/resource/access",
            json={
                "token": token,
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "public"},
            },
        )
        assert_ok(r.status_code == 200 and r.json()["decision"] == "deny", "revoked token not denied")

        # 5. Dashboard should still work
        r = client.get("/dashboard/summary")
        assert_ok(r.status_code == 200, "dashboard summary failed")
        assert_ok("total_events" in r.json(), "dashboard missing total_events")

    print("=== Week4 Stability Report ===")
    print("all stability checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
