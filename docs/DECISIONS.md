# DECISIONS.md - CC-Dashboard 决策日志（ADR）

## ADR-001 前端渲染方案选择 CSS Spritesheet | 2026-04-14

### 状态
已接受

### 背景
办公室视图需要展示 Agent 角色的像素风动画，有三种技术方案可选：CSS Spritesheet / PixiJS / Canvas。

### 决策
选择 CSS Spritesheet 方案，参考 Star-Office-UI 的实现。

### 头脑风暴中考虑的方案
- 方案 A: CSS Spritesheet（选定 — 简单轻量、Star-Office-UI 已验证）
- 方案 B: PixiJS（未选 — 引入重依赖、调试难）
- 方案 C: Canvas（未选 — 开发成本高、事件处理复杂）

### 后果
- 前端保持轻量，不需要 WebGL 知识
- 复杂动画能力有限，但当前需求足够
- 可复用 Star-Office-UI 的 spritesheet 资源和动画模式

---

## ADR-002 自建 Agent Runtime 不使用 LangChain | 2026-04-14

### 状态
已接受

### 背景
需要选择 Agent Runtime 实现方式，有自建/LangChain/CrewAI 三个选项。

### 决策
自建 asyncio Agent，不使用 LangChain 或其他编排框架。

### 头脑风暴中考虑的方案
- 方案 A: 自建 asyncio（选定 — 轻量、可控、无框架依赖）
- 方案 B: LangChain（未选 — 抽象过重、版本不稳定、用户明确排除）
- 方案 C: CrewAI/AutoGen（未选 — 可定制性差、与 UI 集成难）

### 后果
- 需要自己实现并发控制、错误处理、重试机制
- 完全掌控 Agent 状态和上下文管理
- 与前端 WebSocket 集成更直接
- 后续如需接入 LangChain 工具生态，可通过 Model Adapter 层扩展

---

## ADR-003 选择 FastAPI WebSocket 做实时通信 | 2026-04-14

### 状态
已接受

### 背景
前端需要实时接收 Agent 状态变更和消息流，有 WebSocket/SSE/Socket.IO 三种方案。

### 决策
使用 FastAPI 原生 WebSocket。

### 头脑风暴中考虑的方案
- 方案 A: FastAPI WebSocket（选定 — 全双工、低延迟、原生支持）
- 方案 B: SSE（未选 — 单向通信，不支持客户端推送消息给 Agent）
- 方案 C: Socket.IO（未选 — 额外依赖、增加复杂度）

### 后果
- 需要手动处理 WebSocket 重连逻辑
- 延迟可控制在 < 1s
- 前后端通信统一走 WebSocket，REST API 仅做 CRUD

---

## ADR-004 存储：Redis + PostgreSQL 双存储 | 2026-04-14

### 状态
已接受

### 背景
需要选择存储方案，有 Redis+PG/纯PG/Redis+SQLite 三个选项。

### 决策
Redis 做实时状态 + WebSocket 会话管理，PostgreSQL 做持久化存储。

### 头脑风暴中考虑的方案
- 方案 A: Redis + PostgreSQL（选定 — 职责分离、性能好）
- 方案 B: 纯 PostgreSQL（未选 — 实时状态同步性能不足）
- 方案 C: Redis + SQLite（未选 — SQLite 并发受限）

### 后果
- 需要维护两个存储系统
- Redis 宕机不影响持久化数据，但实时状态会丢失
- 后续可考虑 Dragonfly 替代 Redis（API 兼容）

---

## ADR-005 前端采用完全像素风格（参考 Star-Office-UI） | 2026-04-14

### 状态
已接受

### 背景
用户要求前端 UI 参考 Star-Office-UI 的像素美术风格，需要在全局保持风格一致性。

### 决策
整个前端采用完全像素风格（方案 A），包括办公室视图、看板视图、面板、按钮等所有 UI 元素。

### 头脑风暴中考虑的方案
- 方案 A: 完全像素风（选定 — 用户明确要求、风格统一）
- 方案 B: 混合风格（像素角色 + 现代 UI）（未选 — 风格割裂）

### 后果
- 字体：使用 Silkscreen / Press Start 2P 像素风字体
- 色彩：低饱和度像素画调色板（16-32 色）
- 组件：所有 UI 元素（按钮/卡片/面板）用像素边框风格
- 动画：spritesheet 帧动画 + CSS transform
- 需要美术资源投入（角色 spritesheet、场景背景）
- 注意版权：Star-Office-UI 的 LimeZu 资产禁止商用，需使用自有资产
