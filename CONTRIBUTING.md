# Contributing to CC-Dashboard

Thank you for your interest in contributing!

## Development Setup

### Prerequisites

- Python >= 3.11
- Node.js >= 18
- tmux
- tokscale (`npm install -g tokscale`)

### Quick Start

```bash
git clone https://github.com/baidu-qian/cc-dashboard.git
cd cc-dashboard

# Backend
cd backend && pip install -e ".[dev]" && cd ..

# Frontend
cd frontend && npm install && cd ..

# Start
./service.sh start
```

## Development Workflow

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Make your changes
4. Run linting: `cd backend && ruff check app/ tests/`
5. Run tests: `cd backend && pytest tests/ -v`
6. Commit with conventional commits (`feat:`, `fix:`, `docs:`, etc.)
7. Push and create a Pull Request

## Project Structure

- `backend/` - FastAPI backend (Python)
- `frontend/` - Static frontend (Phaser 3 + vanilla JS)
- `service.sh` - Service management script

## Reporting Issues

Please use the GitHub issue templates:
- Bug Report
- Feature Request

## Code Style

- Python: Follow PEP 8, enforced by ruff
- JavaScript: Consistent formatting
- Commits: Conventional commits format
