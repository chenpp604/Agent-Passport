from pathlib import Path

from fastapi.testclient import TestClient


def test_dashboard_summary_endpoint(tmp_path, monkeypatch):
    db_file = tmp_path / "test_week4_dashboard.db"
    policy_file = Path(__file__).resolve().parents[1] / "policies" / "policy_v1.yaml"

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("POLICY_FILE", str(policy_file))
    monkeypatch.setenv("JWT_SECRET", "week4-dashboard-secret")

    from app.main import app

    with TestClient(app) as client:
        client.post("/agents", json={"agent_id": "dashboard_reader", "owner": "ops-team", "role": "reader"})
        issue = client.post(
            "/passport/issue",
            json={
                "agent_id": "dashboard_reader",
                "scope": ["kb.read"],
                "tool_allowlist": ["search_api"],
                "data_domain": ["project_a"],
                "risk_level": "low",
            },
        )
        token = issue.json()["token"]

        client.post(
            "/resource/access",
            json={
                "token": token,
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "public"},
            },
        )
        client.post(
            "/resource/access",
            json={
                "token": token,
                "action": "kb.read",
                "resource": {"domain": "project_a", "classification": "sensitive"},
            },
        )
        summary = client.get("/dashboard/summary")
        assert summary.status_code == 200
        payload = summary.json()
        assert payload["total_events"] >= 2
        assert "deny_rate" in payload
        assert isinstance(payload["top_policies"], list)
