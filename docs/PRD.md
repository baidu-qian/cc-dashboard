# PRD.md - CC-Dashboard 产品需求文档

## CC-Dashboard - v1.0 | 2026-04-14

### 背景

多模型 AI Agent（Claude / Codex / Gemini 等）正在成为主流开发工具，但缺乏统一的可视化管控界面。开发者无法直观看到"谁在做什么、花了多少 token、上下文里有什么"。CC-Dashboard 解决这个问题。

### 目标

1. 提供可视化多 Agent 调度与观测平台
2. 支持任务编排、状态展示、上下文可编辑
3. 支持多模型统一接口（Claude / OpenAI / Gemini）
4. 沉浸式 UI 展示（办公室视图 + 看板视图）

### 非目标（不在 v1 范围内）

- 不做模型训练 / 微调
- 不做 IDE 插件集成
- 不做团队协作 / 多租户（v2 考虑）
- 不做移动端原生 App
- 不做 MCP 协议实现（v2 考虑）
- 不做 LangChain / CrewAI 集成

### 用户故事

- **US-1** 作为开发者，我希望创建一个 Agent 并指定模型，以便它能替我执行任务
- **US-2** 作为开发者，我希望在办公室视图中看到所有 Agent 的实时状态和当前动作，以便我直观了解进度
- **US-3** 作为开发者，我希望在看板视图中管理任务的状态流转（backlog → in_progress → needs_input → complete），以便我掌控任务进度
- **US-4** 作为开发者，我希望点击 Agent 查看其完整上下文并能继续输入，以便我进行 vibe coding 式的交互
- **US-5** 作为开发者，我希望看到每个 Agent 和全局的 token 使用量和成本统计，以便我控制预算
- **US-6** 作为开发者，我希望 Agent 支持 SubAgent 机制（主 Agent 拆任务 → 子 Agent 执行），以便处理复杂任务
- **US-7** 作为开发者，我希望 Agent 能暂停 / 恢复 / 停止，以便我控制执行节奏
- **US-8** 作为开发者，我希望 Agent 上下文自动摘要，以便在气泡中展示简洁状态

### 功能描述

#### F1: Agent 管理
- 创建 Agent（指定名称、模型类型、系统提示词）
- 销毁 Agent
- 查看 Agent 列表及状态
- Agent 状态：idle / working / waiting / error / stopped

#### F2: 任务调度
- 创建任务（指定目标、优先级）
- 分配任务给 Agent
- 任务状态流转：backlog → in_progress → needs_input → complete → failed
- Scheduler 自动分配或手动指定
- SubAgent：主 Agent 可创建子 Agent 执行子任务

#### F3: 上下文可视化与编辑
- 实时展示 Agent 当前上下文（消息列表）
- 自动摘要（用于气泡展示）
- 用户可在右侧面板继续输入（对话式交互）
- 上下文截断 & 摘要策略

#### F4: Token & 成本统计
- 每个 Agent 的 token 使用量（prompt / completion / total）
- 全局汇总统计
- 按模型分类统计
- 成本估算（基于模型定价）

#### F5: UI 沉浸式展示
- **办公室视图**：像素风 Agent 角色在办公室场景中移动，状态映射到不同区域
- **看板视图**：类似 Jira / Linear 的任务卡片管理
- 双视图切换
- WebSocket 实时状态同步

#### F6: Model Adapter 统一接口
- 支持 Claude（Anthropic API）
- 支持 OpenAI（GPT / Codex）
- 支持 Gemini（Google AI）
- 统一 token 统计格式
- 统一流式输出接口

### 验收标准

#### Phase 1 (MVP)
- [ ] AC-1: `POST /api/agents` 创建 Agent，返回 agent_id，`GET /api/agents` 列出所有 Agent
- [ ] AC-2: Agent 能调用 Claude API 完成一次对话，返回结果
- [ ] AC-3: `GET /api/agents/{id}/status` 返回正确状态（idle / working / error）
- [ ] AC-4: `GET /api/stats` 返回 token 统计 JSON，含 prompt_tokens / completion_tokens / total_tokens
- [ ] AC-5: 前端展示 Agent 列表，实时显示状态和 token 统计
- [ ] AC-6: 点击 Agent 展开上下文面板，显示消息历史
- [ ] AC-7: 执行 `pytest` 全部通过

#### Phase 2 (Multi-Agent + Office UI)
- [ ] AC-8: 同时运行 3+ Agent，各自独立工作互不干扰
- [ ] AC-9: 办公室视图中 Agent 角色根据状态移动到对应区域
- [ ] AC-10: Agent 气泡显示自动摘要的当前动作描述
- [ ] AC-11: WebSocket 连接建立后，状态变更在 1s 内推送到前端
- [ ] AC-12: 切换办公室/看板视图无页面刷新

#### Phase 3 (Task System)
- [ ] AC-13: 创建任务并分配给 Agent，任务状态按 backlog → in_progress → complete 流转
- [ ] AC-14: Scheduler 自动将 backlog 任务分配给 idle Agent
- [ ] AC-15: 主 Agent 创建 SubAgent 执行子任务，UI 显示主从关系
- [ ] AC-16: 看板视图中拖拽卡片改变状态

#### Phase 4 (Advanced)
- [ ] AC-17: 用户在右侧面板输入消息，Agent 实时响应
- [ ] AC-18: 被暂停的 Agent 可恢复执行，上下文不丢失
- [ ] AC-19: `GET /api/stats/cost` 返回按模型分类的成本估算
- [ ] AC-20: 支持 2+ 模型（Claude + OpenAI），统一 token 格式输出

### 依赖与约束

- 依赖系统/模块：
  - Anthropic Claude API
  - OpenAI API（Phase 4）
  - Google Gemini API（Phase 4）
- 技术约束：
  - Python 3.11+ 后端
  - Node.js 20+ 前端构建
  - Redis 7+ 实时状态
  - PostgreSQL 15+ 持久化
- 兼容性要求：
  - 浏览器：Chrome / Firefox / Safari 最新版

### 优先级

- Phase 1: **P0** (MVP)
- Phase 2: **P1** (核心体验)
- Phase 3: **P1** (任务系统)
- Phase 4: **P2** (高级能力)
- Phase 5: **P3** (增强)
