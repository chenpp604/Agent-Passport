# Week1 交付物 02：威胁模型（STRIDE）

## 1. 分析对象

- 主体：AI Agent、平台服务、管理员
- 资产：Passport、策略配置、敏感数据、审计日志
- 边界：Agent 侧、API 网关（PEP）、策略决策（PDP）、数据网关、日志服务

## 2. 关键资产分级

- A 级：Passport 签名密钥、策略规则、审计日志主库
- B 级：Agent 元数据、数据标签配置
- C 级：普通访问日志、可公开文档

## 3. STRIDE 威胁清单

| 编号 | STRIDE 分类 | 威胁描述 | 影响 | 风险等级 | 缓解措施 |
|---|---|---|---|---|---|
| T01 | Spoofing | 伪造 Agent 身份发起调用 | 越权访问 | 高 | JWT/JWS 验签、agent_id 绑定、密钥轮换 |
| T02 | Spoofing | 伪造高权限 Passport | 提权 | 高 | Passport 短 TTL、jti 唯一、签名校验失败即拒绝 |
| T03 | Tampering | 篡改策略文件放宽权限 | 批量越权 | 高 | 策略版本签名、变更审批、只读发布 |
| T04 | Tampering | 篡改审计日志掩盖行为 | 追责失效 | 高 | 追加写、不可变存储、审计落双副本 |
| T05 | Repudiation | 调用行为无法归因 | 合规风险 | 中 | trace_id + agent_id + policy_id 强制记录 |
| T06 | Information Disclosure | 低权限访问高敏数据 | 数据泄露 | 高 | 数据分级、domain 限制、deny by default |
| T07 | Information Disclosure | 输出中泄露敏感字段 | 合规违规 | 高 | 输出脱敏、敏感词与模式匹配 |
| T08 | DoS | 高频请求打满策略服务 | 服务不可用 | 中 | 限流、缓存、熔断降级 |
| T09 | Elevation of Privilege | Prompt Injection 诱导高危工具调用 | 越权执行 | 高 | 工具调用前二次鉴权、风险操作白名单 |
| T10 | Elevation of Privilege | 角色配置错误导致过授权 | 横向越权 | 中 | RBAC 基线模板 + ABAC 收敛 + 审批 |

## 4. 威胁优先级排序（Week2-Week3 优先处理）

P0（必须优先）：

- T01/T02：身份与令牌伪造
- T06/T07：敏感数据越界与泄露
- T09：Prompt Injection 导致越权工具调用

P1（并行推进）：

- T03/T04：策略与日志篡改风险
- T08：高并发下服务可用性

P2（后续优化）：

- T10：配置误用导致间接提权

## 5. 安全控制点映射

- C01（身份） -> T01/T02
- C02（策略） -> T03/T10
- C03（数据边界） -> T06/T07
- C04（工具调用治理） -> T09
- C05（审计与留痕） -> T04/T05
- C06（可用性保护） -> T08

## 6. Week1 安全结论

威胁模型已覆盖核心攻击面，P0 风险均有明确技术控制点，可进入 Week2 实现阶段。Week3 必须完成 T01/T02/T06/T09 的实测拦截证据。
