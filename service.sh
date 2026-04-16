#!/usr/bin/env bash
set -euo pipefail

# CC-Dashboard 服务管理脚本
# 用法: ./service.sh [start|stop|restart|status|logs]

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"
PID_DIR="$SCRIPT_DIR/.pids"

BACKEND_PID="$PID_DIR/backend.pid"
FRONTEND_PID="$PID_DIR/frontend.pid"
BACKEND_LOG="$PID_DIR/backend.log"
FRONTEND_LOG="$PID_DIR/frontend.log"

BACKEND_PORT=8000
FRONTEND_PORT=3000
BIND_HOST="0.0.0.0"

# ── 颜色 ──────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
NC='\033[0m'

info()  { echo -e "${CYAN}[INFO]${NC} $*"; }
ok()    { echo -e "${GREEN}[OK]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()   { echo -e "${RED}[ERROR]${NC} $*" >&2; }

# ── 前置检查 ──────────────────────────────────────────
check_deps() {
  local missing=()
  command -v python3 &>/dev/null || missing+=("python3")
  command -v docker  &>/dev/null || missing+=("docker")

  if [ ${#missing[@]} -gt 0 ]; then
    err "缺少依赖: ${missing[*]}"
    exit 1
  fi
}

ensure_env() {
  mkdir -p "$PID_DIR"

  if [ ! -f "$BACKEND_DIR/.env" ]; then
    warn "backend/.env 不存在，自动创建（请填入 ANTHROPIC_API_KEY）"
    cat > "$BACKEND_DIR/.env" << 'EOF'
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/cc_dashboard
REDIS_URL=redis://localhost:6379/0
ANTHROPIC_API_KEY=
DEBUG=true
EOF
    warn "请编辑 backend/.env 填入 ANTHROPIC_API_KEY 后再启动"
  fi
}

# ── 基础设施（Redis + PostgreSQL）─────────────────────
start_infra() {
  if docker compose -f "$SCRIPT_DIR/docker-compose.yml" ps -q 2>/dev/null | grep -q .; then
    ok "Redis + PostgreSQL 已在运行"
    return
  fi

  info "启动 Redis + PostgreSQL ..."
  docker compose -f "$SCRIPT_DIR/docker-compose.yml" up -d

  info "等待 PostgreSQL 就绪 ..."
  local retries=30
  while [ $retries -gt 0 ]; do
    if docker compose -f "$SCRIPT_DIR/docker-compose.yml" exec -T postgres \
        pg_isready -U postgres &>/dev/null; then
      break
    fi
    retries=$((retries - 1))
    sleep 1
  done

  if [ $retries -eq 0 ]; then
    err "PostgreSQL 启动超时"
    exit 1
  fi
  ok "Redis + PostgreSQL 就绪"
}

stop_infra() {
  if docker compose -f "$SCRIPT_DIR/docker-compose.yml" ps -q 2>/dev/null | grep -q .; then
    info "停止 Redis + PostgreSQL ..."
    docker compose -f "$SCRIPT_DIR/docker-compose.yml" down
    ok "基础设施已停止"
  else
    info "基础设施未运行"
  fi
}

# ── 后端 ──────────────────────────────────────────────
start_backend() {
  if [ -f "$BACKEND_PID" ] && kill -0 "$(cat "$BACKEND_PID")" 2>/dev/null; then
    warn "后端已在运行 (PID $(cat "$BACKEND_PID"))"
    return
  fi

  info "启动后端 ..."
  cd "$BACKEND_DIR"

  if [ ! -d ".venv" ]; then
    info "创建 Python 虚拟环境并安装依赖 ..."
    python3 -m venv .venv
    .venv/bin/pip install -e ".[dev]" -q
  fi

  .venv/bin/python -m uvicorn app.main:app \
    --host "$BIND_HOST" \
    --port "$BACKEND_PORT" \
    --reload \
    >> "$BACKEND_LOG" 2>&1 &

  echo $! > "$BACKEND_PID"
  ok "后端已启动 (PID $(cat "$BACKEND_PID"))"
}

stop_backend() {
  if [ -f "$BACKEND_PID" ] && kill -0 "$(cat "$BACKEND_PID")" 2>/dev/null; then
    local pid
    pid=$(cat "$BACKEND_PID")
    info "停止后端 (PID $pid) ..."
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
    rm -f "$BACKEND_PID"
    ok "后端已停止"
  else
    info "后端未运行"
    rm -f "$BACKEND_PID"
  fi
}

# ── 前端（由后端直接托管静态文件，无需单独启动） ──────
start_frontend() {
  info "前端已由后端静态文件服务托管，无需单独启动"
}

stop_frontend() {
  info "前端由后端托管，停止后端即可"
}

# ── 获取本机 IP ───────────────────────────────────────
get_local_ip() {
  local ip
  ip=$(ipconfig getifaddr en0 2>/dev/null || true)
  if [ -z "$ip" ]; then
    ip=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "N/A")
  fi
  echo "$ip"
}

# ── 等待端口就绪 ──────────────────────────────────────
wait_for_port() {
  local port=$1 name=$2 retries=20
  while [ $retries -gt 0 ]; do
    if lsof -i ":$port" -sTCP:LISTEN &>/dev/null 2>&1; then
      return 0
    fi
    retries=$((retries - 1))
    sleep 1
  done
  warn "$name 端口 $port 未在预期时间内就绪，可能仍在启动中"
  return 1
}

# ── 打印访问地址 ──────────────────────────────────────
print_urls() {
  local ip
  ip=$(get_local_ip)

  echo ""
  echo -e "${GREEN}╔═══════════════════════════════════════════════════════╗${NC}"
  echo -e "${GREEN}║       CC-Dashboard 像素办公室已启动                    ║${NC}"
  echo -e "${GREEN}╠═══════════════════════════════════════════════════════╣${NC}"
  echo -e "${GREEN}║${NC}                                                       ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}  ${CYAN}像素办公室 (Star-Office-UI 风格):${NC}                     ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    http://localhost:${BACKEND_PORT}                              ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    http://${ip}:${BACKEND_PORT}                       ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}                                                       ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}  ${CYAN}后端 API:${NC}                                            ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    http://localhost:${BACKEND_PORT}/api/health               ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    http://localhost:${BACKEND_PORT}/docs                     ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}                                                       ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}  ${CYAN}Office API (状态/Agent):${NC}                              ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    http://localhost:${BACKEND_PORT}/status                   ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    http://localhost:${BACKEND_PORT}/agents                   ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}                                                       ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}  ${CYAN}日志:${NC}                                                ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}    tail -f .pids/backend.log                          ${GREEN}║${NC}"
  echo -e "${GREEN}║${NC}                                                       ${GREEN}║${NC}"
  echo -e "${GREEN}╚═══════════════════════════════════════════════════════╝${NC}"
  echo ""
}

# ── 主命令 ────────────────────────────────────────────
cmd_start() {
  check_deps
  ensure_env
  start_infra
  start_backend
  start_frontend

  info "等待服务就绪 ..."
  wait_for_port "$BACKEND_PORT" "后端" || true

  print_urls
}

cmd_stop() {
  stop_frontend
  stop_backend
  stop_infra
  rm -rf "$PID_DIR"
  ok "所有服务已停止"
}

cmd_restart() {
  cmd_stop
  echo ""
  cmd_start
}

cmd_status() {
  echo ""
  echo "CC-Dashboard 服务状态:"
  echo "─────────────────────────"

  if docker compose -f "$SCRIPT_DIR/docker-compose.yml" ps -q 2>/dev/null | grep -q .; then
    ok "Redis + PostgreSQL: 运行中"
  else
    warn "Redis + PostgreSQL: 未运行"
  fi

  if [ -f "$BACKEND_PID" ] && kill -0 "$(cat "$BACKEND_PID")" 2>/dev/null; then
    ok "后端: 运行中 (PID $(cat "$BACKEND_PID"), :${BACKEND_PORT})"
  else
    warn "后端: 未运行"
  fi

  if [ -f "$FRONTEND_PID" ] && kill -0 "$(cat "$FRONTEND_PID")" 2>/dev/null; then
    ok "前端: 运行中 (PID $(cat "$FRONTEND_PID"), :${FRONTEND_PORT})"
  else
    info "前端: 由后端静态托管，见后端状态"
  fi
  echo ""
}

cmd_logs() {
  local target="${1:-all}"
  case "$target" in
    backend)  tail -f "$BACKEND_LOG"  2>/dev/null || err "后端日志不存在，请先启动服务" ;;
    frontend) tail -f "$FRONTEND_LOG" 2>/dev/null || err "前端日志不存在，请先启动服务" ;;
    *)        tail -f "$BACKEND_LOG" "$FRONTEND_LOG" 2>/dev/null || err "日志不存在，请先启动服务" ;;
  esac
}

# ── 入口 ──────────────────────────────────────────────
case "${1:-}" in
  start)   cmd_start ;;
  stop)    cmd_stop ;;
  restart) cmd_restart ;;
  status)  cmd_status ;;
  logs)    cmd_logs "${2:-all}" ;;
  *)
    echo "CC-Dashboard 服务管理"
    echo ""
    echo "用法: $0 <命令>"
    echo ""
    echo "命令:"
    echo "  start    启动所有服务 (Docker + 后端 + 前端)"
    echo "  stop     停止所有服务"
    echo "  restart  重启所有服务"
    echo "  status   查看服务状态"
    echo "  logs     查看日志 [backend|frontend|all]"
    exit 1
    ;;
esac
