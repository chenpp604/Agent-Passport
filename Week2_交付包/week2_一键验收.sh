#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
VENV_DIR="${BACKEND_DIR}/.venv"

PASS_COUNT=0
FAIL_COUNT=0

pass() {
  echo "✅ $1"
  PASS_COUNT=$((PASS_COUNT + 1))
}

fail() {
  echo "❌ $1"
  FAIL_COUNT=$((FAIL_COUNT + 1))
}

check_file() {
  if [[ -f "$1" ]]; then
    pass "文件存在: $1"
  else
    fail "文件缺失: $1"
  fi
}

echo "=== Week2 一键验收开始 ==="
echo "项目根目录: ${ROOT_DIR}"
echo

echo "[1/5] 检查 Week2 交付文档与核心代码..."
check_file "${ROOT_DIR}/Week2_交付包/01_Week2开发完成报告.md"
check_file "${ROOT_DIR}/Week2_交付包/02_接口验收清单.md"
check_file "${ROOT_DIR}/Week2_交付包/03_自检与优化记录.md"
check_file "${BACKEND_DIR}/app/main.py"
check_file "${BACKEND_DIR}/app/security.py"
check_file "${BACKEND_DIR}/app/policy_engine.py"
check_file "${BACKEND_DIR}/app/models.py"
check_file "${BACKEND_DIR}/app/schemas.py"
check_file "${BACKEND_DIR}/tests/test_week2_flow.py"
check_file "${BACKEND_DIR}/policies/policy_v1.yaml"
echo

echo "[2/5] 准备 Python 虚拟环境..."
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
  pass "创建虚拟环境: ${VENV_DIR}"
else
  pass "复用虚拟环境: ${VENV_DIR}"
fi

source "${VENV_DIR}/bin/activate"
pip install -r "${BACKEND_DIR}/requirements.txt" >/dev/null
pass "依赖安装完成"
echo

echo "[3/5] 运行自动化测试..."
if PYTHONPATH="${BACKEND_DIR}" pytest "${BACKEND_DIR}/tests" -q; then
  pass "pytest 全部通过"
else
  fail "pytest 失败"
fi
echo

echo "[4/5] 执行端到端接口验收..."
if ROOT_DIR="${ROOT_DIR}" BACKEND_DIR="${BACKEND_DIR}" PYTHONPATH="${BACKEND_DIR}" python3 <<'PY'
import os
from pathlib import Path

os.environ["DATABASE_URL"] = f"sqlite:///{Path(os.environ['BACKEND_DIR']) / 'week2_acceptance.db'}"
os.environ["POLICY_FILE"] = str(Path(os.environ["BACKEND_DIR"]) / "policies" / "policy_v1.yaml")
os.environ["JWT_SECRET"] = "acceptance-secret"

db_file = Path(os.environ["BACKEND_DIR"]) / "week2_acceptance.db"
if db_file.exists():
    db_file.unlink()

from fastapi.testclient import TestClient
from app.main import app

with TestClient(app) as client:
    r = client.get("/health")
    assert r.status_code == 200 and r.json().get("status") == "ok", "health 检查失败"

    r = client.post("/agents", json={"agent_id": "boss_accept_reader", "owner": "boss-team", "role": "reader"})
    assert r.status_code == 200, "Agent 创建失败"

    r = client.post("/passport/issue", json={
        "agent_id": "boss_accept_reader",
        "scope": ["kb.read"],
        "tool_allowlist": ["search_api"],
        "data_domain": ["project_a"],
        "risk_level": "low"
    })
    assert r.status_code == 200, "Passport 签发失败"
    token = r.json()["token"]

    r = client.post("/resource/access", json={
        "token": token,
        "action": "kb.read",
        "resource": {"domain": "project_a", "classification": "public"},
        "approval_flag": False,
        "masking_enabled": True
    })
    assert r.status_code == 200 and r.json()["decision"] == "allow", "public 访问应 allow"

    r = client.post("/resource/access", json={
        "token": token,
        "action": "kb.read",
        "resource": {"domain": "project_a", "classification": "sensitive"},
        "approval_flag": False,
        "masking_enabled": True
    })
    assert r.status_code == 200 and r.json()["decision"] == "deny", "sensitive 访问应 deny"

    r = client.post("/passport/revoke", json={"token": token, "reason": "boss_acceptance"})
    assert r.status_code == 200 and r.json()["revoked"] is True, "撤销失败"

    r = client.post("/resource/access", json={
        "token": token,
        "action": "kb.read",
        "resource": {"domain": "project_a", "classification": "public"},
        "approval_flag": False,
        "masking_enabled": True
    })
    assert r.status_code == 200 and r.json()["decision"] == "deny", "撤销后访问应 deny"

    r = client.get("/audit/logs?limit=20")
    assert r.status_code == 200 and len(r.json()) >= 3, "审计日志数量不足"

print("E2E acceptance checks passed")
PY
then
  pass "端到端接口验收通过"
else
  fail "端到端接口验收失败"
fi
echo

echo "[5/5] 汇总结果..."
echo "通过项: ${PASS_COUNT}"
echo "失败项: ${FAIL_COUNT}"

if [[ ${FAIL_COUNT} -eq 0 ]]; then
  echo
  echo "🎉 Week2 验收通过"
  exit 0
else
  echo
  echo "⚠️ Week2 验收未通过，请根据失败项修复后重试"
  exit 1
fi
