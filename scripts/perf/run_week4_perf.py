#!/usr/bin/env python3
import os
import statistics
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient


def percentile(values, p):
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = int((len(sorted_vals) - 1) * p)
    return sorted_vals[idx]


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    backend = root / "backend"
    sys.path.insert(0, str(backend))

    db_file = backend / "week4_perf.db"
    if db_file.exists():
        db_file.unlink()

    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["POLICY_FILE"] = str(backend / "policies" / "policy_v1.yaml")
    os.environ["JWT_SECRET"] = "week4-perf-secret"

    from app.main import app

    latencies_ms = []
    total_requests = 200
    with TestClient(app) as client:
        client.post("/agents", json={"agent_id": "perf_reader", "owner": "perf-team", "role": "reader"})
        issue = client.post(
            "/passport/issue",
            json={
                "agent_id": "perf_reader",
                "scope": ["kb.read"],
                "tool_allowlist": ["search_api"],
                "data_domain": ["project_a"],
                "risk_level": "low",
            },
        )
        token = issue.json()["token"]

        for i in range(total_requests):
            classification = "public" if i % 2 == 0 else "sensitive"
            started = time.perf_counter()
            resp = client.post(
                "/resource/access",
                json={
                    "token": token,
                    "action": "kb.read",
                    "resource": {"domain": "project_a", "classification": classification},
                    "masking_enabled": True,
                },
            )
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            if resp.status_code != 200:
                print(f"request failed with status {resp.status_code}")
                return 1
            latencies_ms.append(elapsed_ms)

    avg = statistics.mean(latencies_ms)
    p95 = percentile(latencies_ms, 0.95)
    p99 = percentile(latencies_ms, 0.99)
    throughput = total_requests / (sum(latencies_ms) / 1000.0)

    print("=== Week4 Performance Report ===")
    print(f"requests={total_requests}")
    print(f"avg_ms={avg:.2f}")
    print(f"p95_ms={p95:.2f}")
    print(f"p99_ms={p99:.2f}")
    print(f"throughput_rps={throughput:.2f}")

    # Baseline gate for local MVP.
    return 0 if p95 < 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
