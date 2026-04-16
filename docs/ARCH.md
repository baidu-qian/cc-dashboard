# ARCH.md - CC-Dashboard 架构设计文档

## CC-Dashboard 全系统架构 | 2026-04-14

---

## 头脑风暴方案列表

### 决策点 1：前端渲染方案

| 方案 | 核心思路 | 优点 | 缺点 | 复杂度 |
|------|----------|------|------|--------|
| A: React + CSS Spritesheet | 参考 Star-Office-UI，React 组件封装 spritesheet 动画 | 简单、轻量、已验证 | 复杂动画受限 | 低 |
| B: React + PixiJS | PixiJS 渲染办公室场景 | 动画能力强 | 重依赖、调试难 | 高 |
| C: React + HTML Canvas | 直接 Canvas API | 性能好、灵活 | 开发成本高 | 高 |

**选定方案 A**，理由：Star-Office-UI 已验证 CSS Spritesheet 可行；办公室动画不需要游戏级复杂度；优先投入 Agent Runtime 稳定性。

### 决策点 2：Agent Runtime 实现

| 方案 | 核心思路 | 优点 | 缺点 | 复杂度 |
|------|----------|------|------|--------|
| A: 自建 asyncio Agent | 纯 Python asyncio | 轻量、可控、无框架依赖 | 需自建并发/错误/重试 | 中 |
| B: LangChain Agent | LangChain 框架 | 生态丰富 | 抽象过重、调试难 | 高 |
| C: CrewAI / AutoGen | 现成编排框架 | 快速启动 | 可定制性差 | 中 |

**选定方案 A**，理由：用户明确要求不使用 LangChain；自建 Agent 可完全控制状态和上下文；与 UI 集成更直接。

### 决策点 3：实时通信方案

| 方案 | 核心思路 | 优点 | 缺点 | 复杂度 |
|------|----------|------|------|--------|
| A: FastAPI WebSocket | 原生 WebSocket | 全双工、低延迟 | 需处理重连 | 中 |
| B: SSE | 单向推送 | 简单 | 单向、不支持客户端推送 | 低 |
| C: Socket.IO | 封装库 | 自动重连、房间 | 额外依赖 | 中 |

**选定方案 A**，理由：需要双向通信（用户输入 → Agent）；FastAPI 原生支持；延迟 < 1s。

### 决策点 4：存储方案

| 方案 | 核心思路 | 优点 | 缺点 | 复杂度 |
|------|----------|------|------|--------|
| A: Redis + PostgreSQL | Redis 实时，PG 持久化 | 职责分离、性能好 | 两个存储系统 | 中 |
| B: 纯 PostgreSQL | PG JSONB | 简单 | 实时性能不足 | 低 |
| C: Redis + SQLite | Redis 实时，SQLite 持久化 | 无额外依赖 | SQLite 并发受限 | 中 |

**选定方案 A**，理由：Redis pub/sub 适合实时状态同步；PG 适合关系数据持久化。

---

## 选定方案总结

| 层级 | 技术选型 |
|------|----------|
| 前端框架 | React 18 + TypeScript |
| 前端状态 | Zustand |
| 前端动画 | CSS Spritesheet（参考 Star-Office-UI） |
| 后端框架 | FastAPI (Python 3.11+) |
| 实时通信 | WebSocket (FastAPI 原生) |
| Agent Runtime | 自建 asyncio Agent |
| 模型适配 | 自建 Model Adapter（统一接口） |
| 实时存储 | Redis 7+ |
| 持久化存储 | PostgreSQL 15+ |
| 包管理 | uv (Python) / pnpm (Node) |

---

## 架构图

```
┌──────────────────────────────────────────────┐
│                  Frontend                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────────┐ │
│  │ Office   │ │ Kanban   │ │ Context Panel│ │
│  │ View     │ │ View     │ │ (右侧面板)    │ │
│  └────┬─────┘ └────┬─────┘ └──────┬───────┘ │
│       └──────┬──────┘             │          │
│          Zustand Store            │          │
└──────────────┬────────────────────┘          │
               │ WebSocket + REST API          │
┌──────────────┴─────────────────────────────┐
│              Backend (FastAPI)              │
│                                             │
│  ┌─────────────┐ ┌──────────────┐          │
│  │ API Router  │ │ WS Manager   │          │
│  │ (REST)      │ │ (WebSocket)  │          │
│  └──────┬──────┘ └──────┬───────┘          │
│         └───────┬────────┘                  │
│  ┌──────────────┴─────────────────────┐     │
│  │         Agent Runtime              │     │
│  │  ┌──────────┐ ┌─────────────────┐  │     │
│  │  │ Agent    │ │ Scheduler       │  │     │
│  │  │ Manager  │ │ (任务分配/并发)   │  │     │
│  │  └────┬─────┘ └───────┬─────────┘  │     │
│  │       └───────┬───────┘             │     │
│  │  ┌────────────┴──────────────────┐  │     │
│  │  │     Model Adapter Layer       │  │     │
│  │  │  Claude | OpenAI | Gemini     │  │     │
│  │  └───────────────────────────────┘  │     │
│  └──────────────────────────────────────┘     │
│                                               │
│  ┌──────────────┐ ┌─────────────────────┐    │
│  │ Event Bus    │ │ Context Summarizer  │    │
│  │ (状态变更通知)│ │ (上下文摘要)         │    │
│  └──────┬───────┘ └────────┬────────────┘    │
└─────────┼──────────────────┼─────────────────┘
          │                  │
┌─────────┴─────┐ ┌─────────┴─────────────────┐
│    Redis      │ │    PostgreSQL              │
│  (实时状态)    │ │  (持久化: Agent/Task/Stats) │
└───────────────┘ └────────────────────────────┘
```

---

## 关键接口定义

### REST API

```
POST   /api/agents              # 创建 Agent
GET    /api/agents              # 列出所有 Agent
GET    /api/agents/{id}         # 获取 Agent 详情
DELETE /api/agents/{id}         # 销毁 Agent
POST   /api/agents/{id}/pause   # 暂停 Agent
POST   /api/agents/{id}/resume  # 恢复 Agent
POST   /api/agents/{id}/stop    # 停止 Agent
POST   /api/agents/{id}/chat    # 发送消息给 Agent

GET    /api/tasks               # 列出所有任务
POST   /api/tasks               # 创建任务
PATCH  /api/tasks/{id}          # 更新任务状态

GET    /api/stats               # 全局统计
GET    /api/stats/agents/{id}   # 单 Agent 统计

GET    /api/health              # 健康检查
```

### WebSocket 消息格式

```json
{
  "type": "agent_status_changed",
  "agent_id": "uuid-string",
  "status": "working",
  "summary": "正在分析 K8s 部署配置...",
  "tokens": { "prompt": 1200, "completion": 300, "total": 1500 }
}
```

```json
{
  "type": "agent_message",
  "agent_id": "uuid-string",
  "content": "分析完成，发现 3 个问题...",
  "is_streaming": true
}
```

```json
{
  "type": "user_message",
  "agent_id": "uuid-string",
  "content": "请修复第一个问题"
}
```

### Model Adapter 统一接口

```python
class ModelAdapter(Protocol):
    async def chat(self, messages: list[Message]) -> ModelResponse: ...
    async def stream(self, messages: list[Message]) -> AsyncIterator[str]: ...
    def get_token_usage(self) -> TokenUsage: ...

@dataclass
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

@dataclass
class ModelResponse:
    content: str
    usage: TokenUsage
    model: str
    finish_reason: str
```

---

## 数据模型

### PostgreSQL 表结构

```sql
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    model_type VARCHAR(20) NOT NULL,
    system_prompt TEXT,
    status VARCHAR(20) DEFAULT 'idle',
    parent_agent_id UUID REFERENCES agents(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    status VARCHAR(20) DEFAULT 'backlog',
    priority INT DEFAULT 0,
    agent_id UUID REFERENCES agents(id),
    parent_task_id UUID REFERENCES tasks(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES agents(id),
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    token_count INT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE token_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES agents(id),
    model_type VARCHAR(20) NOT NULL,
    prompt_tokens INT NOT NULL,
    completion_tokens INT NOT NULL,
    total_tokens INT NOT NULL,
    estimated_cost_usd DECIMAL(10, 6),
    recorded_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Redis 数据结构

```
agent:{id}:status     → { status, summary, last_update }
agent:{id}:context    → JSON list of recent messages
ws:connections        → { agent_id: ws_connection_id }
scheduler:queue       → sorted set (priority-based)
stats:global          → { total_agents, active_agents, total_tokens }
```

---

## 兼容性分析

- 破坏性改动：无（全新项目）
- 回滚方案：Git revert + Alembic migration downgrade

---

## 项目目录结构

```
cc-dashboard/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/
│   │   │   ├── agents.py
│   │   │   ├── tasks.py
│   │   │   ├── stats.py
│   │   │   └── ws.py
│   │   ├── core/
│   │   │   ├── agent.py
│   │   │   ├── scheduler.py
│   │   │   ├── event_bus.py
│   │   │   └── context.py
│   │   ├── models/
│   │   │   ├── adapter.py
│   │   │   ├── claude.py
│   │   │   ├── openai.py
│   │   │   └── gemini.py
│   │   ├── db/
│   │   │   ├── database.py
│   │   │   ├── redis.py
│   │   │   └── models.py
│   │   └── schemas/
│   │       └── api.py
│   ├── migrations/
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── office/
│   │   │   ├── kanban/
│   │   │   ├── panel/
│   │   │   └── common/
│   │   ├── hooks/
│   │   ├── stores/
│   │   ├── services/
│   │   ├── styles/
│   │   └── types/
│   ├── public/assets/
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   ├── PRD.md
│   ├── ARCH.md
│   ├── TASKS.md
│   ├── RISKS.md
│   └── DECISIONS.md
├── docker-compose.yml
├── .env.example
└── .gitignore
```
