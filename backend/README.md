# Agent Passport Backend（Week2）

## 1. 快速启动

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## 2. 目标能力（Week2）

- Agent 注册与查询
- Passport 签发、验证、撤销
- 策略决策（RBAC + ABAC）
- 受控资源访问
- 审计日志查询

## 3. 核心接口

- `POST /agents`
- `GET /agents/{agent_id}`
- `PATCH /agents/{agent_id}/status`
- `POST /passport/issue`
- `POST /passport/verify`
- `POST /passport/revoke`
- `POST /policy/evaluate`
- `POST /resource/access`
- `GET /audit/logs`
- `GET /dashboard/summary`

## 4. 工程说明

- 默认使用 SQLite，便于本地快速跑通
- 生产环境可替换为 PostgreSQL（修改 `DATABASE_URL`）
- 撤销列表使用数据库持久化，确保服务重启不丢失
- 策略文件来自 Week1 基线（`policies/policy_v1.yaml`）
- Week4 增加了安全看板汇总接口与性能/稳定性脚本
