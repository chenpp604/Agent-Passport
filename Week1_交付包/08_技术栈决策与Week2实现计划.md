# Week1 交付物 08：技术栈决策与 Week2 实现计划

## 1. 技术栈决策（冻结版）

## 1.1 后端

- 选型：FastAPI（Python 3.11）
- 理由：开发效率高、类型提示友好、适合快速构建安全中间件链路

## 1.2 数据层

- PostgreSQL：存储 Agent、Policy、AuditLog
- Redis：存储 Passport 撤销列表（jti blacklist）和缓存

## 1.3 安全鉴权

- JWT/JWS：Passport 承载与签名验证
- PyJWT/JOSE：令牌签发与验签
- 短 TTL：控制令牌泄露影响面

## 1.4 前端

- React + Vite：最小控制台（策略结果、审计查询、演示页面）

## 1.5 可观测

- 结构化 JSON 日志 + trace_id
- 关键事件必落库：verify_failed、policy_denied、policy_allowed

## 2. 方案取舍说明

- 暂不引入复杂微服务拆分，先做模块化单体保证交付速度
- 暂不强依赖 OPA，先实现轻量策略执行器降低集成风险
- 暂不构建复杂前端权限后台，聚焦演示闭环与安全证据

## 3. Week2 详细执行计划（工程任务）

## Day 8（初始化）

- 初始化后端工程目录与配置
- 建立数据库连接与迁移框架
- 建立统一响应、错误码、日志中间件

## Day 9（Agent 服务）

- 实现 Agent 注册/查询/状态更新接口
- 增加基础单元测试

## Day 10（Passport 服务）

- 实现签发、验签、过期校验
- 增加 jti 唯一性与 claims 校验

## Day 11（撤销机制）

- 实现撤销 API
- 接入 Redis 黑名单检查
- 补充撤销即时生效测试

## Day 12（PDP/PEP）

- 实现策略评估接口与中间件调用链
- 对接 `05_策略清单_v1.yaml`

## Day 13（数据边界）

- 接入数据域与敏感级别校验
- 返回拒绝原因与 policy_id

## Day 14（联调与验收）

- 跑通端到端流程
- 输出 Week2 联调报告

## 4. Week2 验收门槛

- 可以发起请求并完成 allow/deny 决策
- Passport 过期与撤销均能拦截
- 审计日志可通过 trace_id 回查
- 至少 5 条策略被真实触发并验证结果
