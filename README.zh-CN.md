# CC-Dashboard

**[中文](README.zh-CN.md)** | **[English](README.md)** | **[日本語](README.ja.md)** | **[한국어](README.ko.md)**

多模型 AI Agent 调度与观测平台，配备像素风格办公室界面。

## 截图

### 像素办公室

![办公室](screenshots/office.png)

### 任务看板

![看板](screenshots/kanban.png)

## 功能特性

- **像素办公室** - Phaser 3 像素风游戏场景，AI Agent 以动画角色形式出现在办公室中
- **任务看板** - 拖拽式看板，自动检测 Agent 状态（待办 / 进行中 / 需要输入 / 已完成）
- **多工具检测** - 自动发现运行中的 Claude Code、Gemini CLI、Codex、OpenCode、Qwen、Trae 等
- **实时终端** - 通过 xterm.js WebSocket 桥接连接到 Agent 的 tmux 会话，支持滚动浏览
- **Agent 对话** - 通过 tmux send-keys 直接在办公室页面与 Agent 对话
- **Token 追踪** - 通过 `tokscale` 显示聚合的 Token 使用量和费用
- **服务端持久化** - 看板任务位置和设置通过服务端存储跨浏览器同步

## 环境要求

| 依赖 | 版本 | 安装方式 |
|---|---|---|
| Python | >= 3.11 | `brew install python` 或 [python.org](https://python.org) |
| Node.js | >= 18 | `brew install node` |
| tmux | 任意版本 | `brew install tmux` |
| tokscale | 最新版 | `npm install -g tokscale` |

## 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/baidu-qian/cc-dashboard.git
cd cc-dashboard

# 2. 安装后端依赖
cd backend
pip install -e .
cd ..

# 3. 安装前端依赖
cd frontend
npm install
cd ..

# 4. 启动服务
./service.sh start
```

浏览器打开 http://localhost:8000

## 服务管理

```bash
./service.sh start     # 启动后端 + 前端
./service.sh stop      # 停止所有服务
./service.sh restart   # 重启所有服务
./service.sh status    # 查看运行状态
./service.sh logs      # 查看后端日志
```

## 项目结构

```
cc-dashboard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── office.py      # 主 API：Agent、终端、tokscale、持久化
│   │   ├── main.py            # FastAPI 应用 + WebSocket 终端桥接
│   │   └── ...
│   ├── pyproject.toml
│   └── run.sh
├── frontend/
│   └── static/
│       ├── index.html          # 像素办公室（Phaser 3 游戏）
│       ├── game.js             # 游戏逻辑
│       ├── kanban.html         # 任务看板
│       └── ...                 # 精灵图、字体、素材
├── service.sh                  # 服务管理脚本
├── state.json                  # 运行时状态（自动生成）
└── .env.example                # 环境变量模板
```

## API 接口

| 接口 | 方法 | 说明 |
|---|---|---|
| `/status` | GET | 办公室状态及 Agent 列表 |
| `/agents` | GET | 检测到的 AI 工具进程 |
| `/agents/{id}/context` | GET | Agent 进程详情 + tmux 会话 |
| `/agents/{id}/history` | GET | tmux 滚动缓冲区内容 |
| `/agents/{id}/send-input` | POST | 向 Agent tmux 会话发送文本 |
| `/processes/claude` | POST | 创建新的 Claude Code Agent |
| `/processes/{id}/stop` | POST | 停止/销毁 Agent |
| `/tokscale-stats` | GET | 从 tokscale 获取 Token 用量和费用 |
| `/user-data` | GET/POST | 持久化用户偏好设置 |
| `/ws/terminal/{session}` | WS | WebSocket 终端桥接 |

## 键盘快捷键

### 看板终端

| 按键 | 功能 |
|---|---|
| `Shift + 上/下` | 终端滚动 3 行 |
| `PageUp / PageDown` | 终端滚动一页 |
| `Home / End` | 滚动到顶部/底部 |
| `Esc` | 关闭终端 |

### 上下文面板

| 按键 | 功能 |
|---|---|
| `上 / 下` | 滚动历史输出 |
| `PageUp / PageDown` | 滚动一页 |

## 环境变量

复制 `.env.example` 为 `.env` 并配置：

```bash
# 可选：Anthropic API Key，用于 Claude Code Agent
ANTHROPIC_API_KEY=sk-ant-...
```

## 技术栈

- **后端**: Python 3.11+, FastAPI, uvicorn
- **前端**: Phaser 3.80（游戏）、原生 HTML/JS（看板）
- **终端**: xterm.js + WebSocket PTY 桥接 + tmux
- **Token 统计**: [tokscale](https://github.com/nicepkg/tokscale)

## 许可证

MIT
