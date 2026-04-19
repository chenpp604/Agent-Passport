#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
VENV_DIR="${BACKEND_DIR}/.venv"

PASS=0
FAIL=0

ok() {
  echo "✅ $1"
  PASS=$((PASS + 1))
}

bad() {
  echo "❌ $1"
  FAIL=$((FAIL + 1))
}

must_file() {
  if [[ -f "$1" ]]; then
    ok "存在文件: $1"
  else
    bad "缺失文件: $1"
  fi
}

echo "=== Week4 一键验收开始 ==="
echo "ROOT=${ROOT_DIR}"
echo

echo "[1/4] 检查交付文件"
must_file "${ROOT_DIR}/Week4_交付包/01_Week4开发完成报告.md"
must_file "${ROOT_DIR}/Week4_交付包/02_Demo脚本_5分钟版.md"
must_file "${ROOT_DIR}/Week4_交付包/03_答辩QnA.md"
must_file "${ROOT_DIR}/Week4_交付包/04_验收清单.md"
must_file "${ROOT_DIR}/scripts/perf/run_week4_perf.py"
must_file "${ROOT_DIR}/scripts/stability/run_week4_stability.py"
must_file "${BACKEND_DIR}/tests/test_week4_dashboard.py"
echo

echo "[2/4] 准备环境"
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
  ok "创建虚拟环境"
else
  ok "复用虚拟环境"
fi
source "${VENV_DIR}/bin/activate"
pip install -r "${BACKEND_DIR}/requirements.txt" >/dev/null
ok "安装依赖完成"
echo

echo "[3/4] 运行测试"
if PYTHONPATH="${BACKEND_DIR}" pytest "${BACKEND_DIR}/tests" -q; then
  ok "自动化测试通过"
else
  bad "自动化测试失败"
fi
echo

echo "[4/4] 运行性能与稳定性脚本"
if PYTHONPATH="${BACKEND_DIR}" python "${ROOT_DIR}/scripts/perf/run_week4_perf.py"; then
  ok "性能压测通过"
else
  bad "性能压测失败"
fi

if PYTHONPATH="${BACKEND_DIR}" python "${ROOT_DIR}/scripts/stability/run_week4_stability.py"; then
  ok "稳定性验证通过"
else
  bad "稳定性验证失败"
fi
echo

echo "通过项: ${PASS}"
echo "失败项: ${FAIL}"
if [[ ${FAIL} -eq 0 ]]; then
  echo "🎉 Week4 验收通过"
  exit 0
fi
echo "⚠️ Week4 验收失败"
exit 1
