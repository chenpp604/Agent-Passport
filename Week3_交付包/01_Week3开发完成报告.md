# Week3 开发完成报告（Day15-Day21）

## 1. 本周目标

- 增加高危工具调用二次鉴权
- 增加 Prompt Injection 防护
- 增加敏感数据检测与脱敏/阻断
- 提供三类攻击用例并验证拦截

## 2. 已完成能力

### 2.1 Prompt Injection 防护

- 新增 `backend/app/guards.py`
- 检测高危提示模式（如“ignore previous instructions”）
- 对 `tool.invoke` 请求在执行前进行注入检查
- 命中后直接拒绝并写入审计，策略标识：`PROMPT_INJECTION_BLOCKED`

### 2.2 高危工具二次鉴权

- 在 `resource/access` 与 `policy/evaluate` 中增加高危检查
- 当 `tool_risk=high` 且 `approval_flag=false` 时拒绝
- 拒绝策略标识：`HIGH_RISK_APPROVAL_REQUIRED`

### 2.3 敏感数据治理

- 新增 `backend/app/data_protection.py`
- 支持 email/手机号/身份证号检测
- 未开启 masking 时拒绝返回（`MASKING_REQUIRED`）
- 开启 masking 时自动脱敏返回

### 2.4 攻击脚本与验证

- 新增 `scripts/attack_cases/run_week3_attacks.py`
- 实现三类攻击回放：
  - A：越权读取敏感数据
  - B：伪造令牌
  - C：Prompt Injection 诱导高危调用
- 结果：3/3 全部被拦截

## 3. 测试结果

- 自动化测试：`3 passed`
  - `backend/tests/test_week2_flow.py`
  - `backend/tests/test_week3_security.py`
- 攻击仿真脚本：`3/3 attacks blocked`

## 4. 结论

Week3 目标全部完成，系统已具备“策略拦截 + 输入防护 + 数据治理 + 审计留痕”的安全闭环，可进入 Week4 演示打磨与最终交付阶段。
