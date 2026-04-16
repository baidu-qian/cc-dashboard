# CC-Dashboard

**[中文](README.zh-CN.md)** | **[English](README.md)** | **[日本語](README.ja.md)** | **[한국어](README.ko.md)**

Multi-model AI Agent scheduling and observation platform with a pixel-art office interface.

## Screenshots

### Pixel Office

![Office](screenshots/office.png)

### Task Kanban

![Kanban](screenshots/kanban.png)

## Features

- **Pixel Office** - Phaser 3 pixel-art game where AI agents appear as animated guests in an office scene
- **Task Kanban** - Drag-and-drop kanban board with automatic status detection (Backlog / In Progress / Needs Input / Complete)
- **Multi-Tool Detection** - Automatically discovers running Claude Code, Gemini CLI, Codex, OpenCode, Qwen, Trae and more
- **Live Terminal** - Connect to agent tmux sessions via xterm.js WebSocket bridge with scroll support
- **Agent Dialog** - Chat with agents directly from the office page via tmux send-keys
- **Token Tracking** - Displays aggregated token usage and cost via `tokscale`
- **Server-Side Persistence** - Kanban task positions and settings persist across browsers via server storage

## Prerequisites

| Dependency | Version | Install |
|---|---|---|
| Python | >= 3.11 | `brew install python` or [python.org](https://python.org) |
| Node.js | >= 18 | `brew install node` |
| tmux | any | `brew install tmux` |
| tokscale | latest | `npm install -g tokscale` |

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/baidu-qian/cc-dashboard.git
cd cc-dashboard

# 2. Install backend dependencies
cd backend
pip install -e .
cd ..

# 3. Install frontend dependencies
cd frontend
npm install
cd ..

# 4. Start the service
./service.sh start
```

Open http://localhost:8000 in your browser.

## Service Management

```bash
./service.sh start     # Start backend + frontend
./service.sh stop      # Stop all services
./service.sh restart   # Restart all services
./service.sh status    # Check running status
./service.sh logs      # Tail backend logs
```

## Architecture

```
cc-dashboard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── office.py      # Main API: agents, terminal, tokscale, persistence
│   │   ├── main.py            # FastAPI app + WebSocket terminal bridge
│   │   └── ...
│   ├── pyproject.toml
│   └── run.sh
├── frontend/
│   └── static/
│       ├── index.html          # Pixel office (Phaser 3 game)
│       ├── game.js             # Game logic
│       ├── kanban.html         # Task kanban board
│       └── ...                 # Sprites, fonts, assets
├── service.sh                  # Service management script
├── state.json                  # Runtime state (auto-generated)
└── .env.example                # Environment variables template
```

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/status` | GET | Office state with agent list |
| `/agents` | GET | Detected AI tool processes |
| `/agents/{id}/context` | GET | Agent process details + tmux session |
| `/agents/{id}/history` | GET | tmux scrollback buffer |
| `/agents/{id}/send-input` | POST | Send text to agent tmux session |
| `/processes/claude` | POST | Create new Claude Code agent |
| `/processes/{id}/stop` | POST | Stop/destroy an agent |
| `/tokscale-stats` | GET | Token usage and cost from tokscale |
| `/user-data` | GET/POST | Persistent user preferences |
| `/ws/terminal/{session}` | WS | WebSocket terminal bridge |

## Keyboard Shortcuts

### Kanban Terminal

| Key | Action |
|---|---|
| `Shift + Up/Down` | Scroll terminal 3 lines |
| `PageUp / PageDown` | Scroll terminal one page |
| `Home / End` | Scroll to top/bottom |
| `Esc` | Close terminal |

### Context Panel

| Key | Action |
|---|---|
| `Up / Down` | Scroll history output |
| `PageUp / PageDown` | Scroll history one page |

## Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Optional: Anthropic API key for Claude Code agents
ANTHROPIC_API_KEY=sk-ant-...
```

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, uvicorn
- **Frontend**: Phaser 3.80 (game), vanilla HTML/JS (kanban)
- **Terminal**: xterm.js + WebSocket PTY bridge + tmux
- **Token Stats**: [tokscale](https://github.com/nicepkg/tokscale)

## License

MIT
