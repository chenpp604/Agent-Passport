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

echo "=== Week3 一键验收开始 ==="
echo "项目根目录: ${ROOT_DIR}"
echo

echo "[1/4] 检查关键文件..."
check_file "${BACKEND_DIR}/app/guards.py"
check_file "${BACKEND_DIR}/app/data_protection.py"
check_file "${BACKEND_DIR}/tests/test_week3_security.py"
check_file "${ROOT_DIR}/scripts/attack_cases/run_week3_attacks.py"
check_file "${ROOT_DIR}/Week3_交付包/01_Week3开发完成报告.md"
check_file "${ROOT_DIR}/Week3_交付包/02_验收清单.md"
echo

echo "[2/4] 准备运行环境..."
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
  pass "创建虚拟环境"
else
  pass "复用虚拟环境"
fi
source "${VENV_DIR}/bin/activate"
pip install -r "${BACKEND_DIR}/requirements.txt" >/dev/null
pass "依赖安装完成"
echo

echo "[3/4] 运行自动化测试..."
if PYTHONPATH="${BACKEND_DIR}" pytest "${BACKEND_DIR}/tests" -q; then
  pass "pytest 通过"
else
  fail "pytest 失败"
fi
echo

echo "[4/4] 运行攻击仿真脚本..."
if PYTHONPATH="${BACKEND_DIR}" python "${ROOT_DIR}/scripts/attack_cases/run_week3_attacks.py"; then
  pass "攻击仿真通过（3/3 拦截）"
else
  fail "攻击仿真失败"
fi
echo

echo "通过项: ${PASS_COUNT}"
echo "失败项: ${FAIL_COUNT}"

if [[ ${FAIL_COUNT} -eq 0 ]]; then
  echo "🎉 Week3 验收通过"
  exit 0
fi

echo "⚠️ Week3 验收未通过"
exit 1
