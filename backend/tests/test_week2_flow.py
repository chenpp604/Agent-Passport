from pathlib import Path

from fastapi.testclient import TestClient


def test_week2_main_flow(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    policy_file = Path(__file__).resolve().parents[1] / "policies" / "policy_v1.yaml"

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("POLICY_FILE", str(policy_file))
    monkeypatch.setenv("JWT_SECRET", "test-secret")

    from app.main import app

    with TestClient(app) as client:
        create_resp = client.post(
            "/agents",
            json={"agent_id": "agent_reader_01", "owner": "team-alpha", "role": "reader"},
        )
        assert create_resp.status_code == 200

        issue_resp = client.post(
            "/passport/issue",
            json={
                "agent_id": "agent_reader_01",
                "scope": ["kb.read"],
                "tool_allowlist": ["search_api"],
                "data_domain": ["project_a"],
                "risk_level": "low",
            },
        )
        assert issue_resp.status_code == 200
        token = issue_resp.json()["token"]

        allow_resp = client.post(
            "/resource/access",
            json={
                "token": token,
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "public"},
                "approval_flag": False,
                "masking_enabled": True,
            },
        )
        assert allow_resp.status_code == 200
        assert allow_resp.json()["decision"] == "allow"

        deny_resp = client.post(
            "/resource/access",
            json={
                "token": token,
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "sensitive"},
                "approval_flag": False,
                "masking_enabled": True,
            },
        )
        assert deny_resp.status_code == 200
        assert deny_resp.json()["decision"] == "deny"

        revoke_resp = client.post("/passport/revoke", json={"token": token, "reason": "test_revoke"})
        assert revoke_resp.status_code == 200

        revoked_resp = client.post(
            "/resource/access",
            json={
                "token": token,
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "public"},
                "approval_flag": False,
                "masking_enabled": True,
            },
        )
        assert revoked_resp.status_code == 200
        assert revoked_resp.json()["decision"] == "deny"

        logs_resp = client.get("/audit/logs?limit=20")
        assert logs_resp.status_code == 200
        assert len(logs_resp.json()) >= 3
