# TASKS.md - CC-Dashboard 任务拆分与追踪

## CC-Dashboard Phase 1 (MVP) | 2026-04-14

### 任务列表

#### Wave 1: 项目基础设施 (W1)

| ID | 任务描述 | Wave | 负责 sub-agent | 依赖 | 状态 |
|----|----------|------|----------------|------|------|
| T1 | 初始化 monorepo 结构（backend/ + frontend/ + docker-compose） | W1 | general-purpose | 无 | ✅ |
| T2 | 配置 Python 后端（FastAPI + pyproject.toml + uv） | W1 | general-purpose | T1 | ✅ |
| T3 | 配置 React 前端（Vite + TypeScript + Zustand） | W1 | general-purpose | T1 | ✅ |
| T4 | 配置 Docker Compose（Redis + PostgreSQL + backend + frontend） | W1 | general-purpose | T1 | ✅ |
| T5 | 配置数据库迁移（Alembic + 初始 schema） | W1 | general-purpose | T2, T4 | ✅ |

#### Wave 2: 后端核心 (W2) — Agent Runtime

| ID | 任务描述 | Wave | 负责 sub-agent | 依赖 | 状态 |
|----|----------|------|----------------|------|------|
| T6 | 实现 Model Adapter 基类 + Claude Adapter | W2 | general-purpose | T2 | ✅ |
| T7 | 实现 Agent Runtime 核心（Agent 类 + 状态管理） | W2 | general-purpose | T6 | ✅ |
| T8 | 实现 Event Bus（状态变更通知） | W2 | general-purpose | T2 | ✅ |
| T9 | 实现 Redis 状态管理层 | W2 | general-purpose | T4, T8 | ✅ |
| T10 | 实现 PostgreSQL 数据持久化（SQLAlchemy models + CRUD） | W2 | general-purpose | T5 | ✅ |

#### Wave 3: 后端 API + 集成 (W3)

| ID | 任务描述 | Wave | 负责 sub-agent | 依赖 | 状态 |
|----|----------|------|----------------|------|------|
| T11 | 实现 Agent REST API（CRUD + chat + pause/resume/stop） | W3 | general-purpose | T7, T10 | ✅ |
| T12 | 实现 WebSocket 端点（状态推送 + 消息流） | W3 | general-purpose | T9, T11 | ✅ |
| T13 | 实现 Stats API（token 统计 + 全局汇总） | W3 | general-purpose | T10, T11 | ✅ |
| T14 | 实现 Context Summarizer（上下文自动摘要） | W3 | general-purpose | T6, T7 | ✅ |
| T15 | 后端集成测试（pytest） | W3 | general-purpose | T11, T12, T13 | ✅ |

#### Wave 4: 前端 MVP — 像素风格 (W4)

| ID | 任务描述 | Wave | 负责 sub-agent | 依赖 | 状态 |
|----|----------|------|----------------|------|------|
| T16 | 实现 Zustand store + API service 层 | W4 | general-purpose | T3 | ✅ |
| T16a | 创建像素风 CSS Token 系统 + 像素字体引入（Silkscreen） | W4 | general-purpose | T3 | ✅ |
| T16b | 准备 spritesheet 美术资源（角色动画帧 + 场景背景） | W4 | general-purpose | 无 | ✅ |
| T17 | 实现 WebSocket hook（连接 + 消息处理） | W4 | general-purpose | T3 | ✅ |
| T18 | 实现 Agent 列表页（像素风：状态 + token 统计 + AgentSprite） | W4 | general-purpose | T16, T17, T16a, T16b | ✅ |
| T19 | 实现右侧面板（像素边框：上下文展示 + PixelChatInput） | W4 | general-purpose | T16, T16a | ✅ |
| T20 | 前端集成 + 端到端验证 | W4 | general-purpose | T18, T19 | ✅ |

#### Wave 5: 审查与验收 (W5)

| ID | 任务描述 | Wave | 负责 sub-agent | 依赖 | 状态 |
|----|----------|------|----------------|------|------|
| T21 | 代码审查（后端） | W5 | code-reviewer | T15 | ✅ |
| T22 | 代码审查（前端） | W5 | code-reviewer | T20 | ✅ |
| T23 | 验收（对照 PRD.md Phase 1 AC-1~AC-7） | W5 | Claude | T21, T22 | ✅ |

> Wave 相同 = 可并行启动；Wave 不同 = 必须串行等待上一 Wave 全部完成。
> 状态标记：⬜ 待开始 | 🔄 进行中 | ✅ 完成 | ❌ 阻塞

### 阻塞记录

> 当前无阻塞。

### 上下文检查点

> W1 完成后记录一次。
