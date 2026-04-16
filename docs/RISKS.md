# RISKS.md - CC-Dashboard 风险登记册

| ID | 风险描述 | 概率 | 影响 | 应对措施 | 状态 |
|----|----------|------|------|----------|------|
| R1 | Agent 上下文无限增长导致内存爆炸 | 高 | 高 | 实现 Context Summarizer，设置 max_context_messages 限制，超过阈值自动摘要 | 监控中 |
| R2 | 多 Agent 并发时状态竞争 | 中 | 高 | 使用 asyncio.Lock 保护共享资源，Redis 原子操作 | 监控中 |
| R3 | Model API 限流/超时导致 Agent 卡住 | 高 | 中 | 实现重试机制（exponential backoff），设置请求超时，超时后 Agent 状态标为 error | 监控中 |
| R4 | WebSocket 连接断开导致状态丢失 | 中 | 中 | 客户端自动重连 + 状态恢复（从 Redis 读取最新状态） | 监控中 |
| R5 | 不同模型的 token 统计格式不统一 | 中 | 中 | Model Adapter 层统一封装为 TokenUsage 数据类，各 adapter 内部转换 | 监控中 |
| R6 | UI 动画性能问题（多 Agent 同时移动） | 低 | 中 | CSS Spritesheet 方案本身性能好；限制同时展示的 Agent 数量 | 监控中 |
| R7 | 前端状态管理复杂度失控 | 中 | 中 | 使用 Zustand 单一 store，避免状态分散；严格定义 state shape | 监控中 |
| R8 | 数据库迁移与模型不匹配 | 低 | 高 | 使用 Alembic 管理，每次 schema 变更自动生成 migration | 监控中 |
| R9 | 美术资源版权问题（Star-Office-UI 的 LimeZu 资产禁止商用） | 高 | 中 | 使用自有/允许商用的像素画资产；itch.io 上有免费可商用资源；也可 AI 生图 | 监控中 |
| R10 | spritesheet 动画帧不流畅 | 低 | 中 | 使用 webp 格式、150ms 帧间隔、控制 spritesheet 尺寸 | 监控中 |
