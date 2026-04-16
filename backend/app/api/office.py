"""Star-Office-UI compatible API endpoints.

Provides /status, /agents, /set_state etc. that the Phaser frontend expects.
Maps detected Claude/AI tool processes to Star-Office-UI agent format.
"""

from __future__ import annotations

import asyncio
import fcntl
import json
import os
import pty
import re
import signal
import subprocess
import struct
import termios
import time
from pathlib import Path

from fastapi import APIRouter, Request, WebSocket

router = APIRouter(tags=["office"])

# --- State management ---

OFFICE_STATE_FILE = Path(__file__).resolve().parents[3] / "state.json"

TOOL_DEFINITIONS = [
    {
        "name": "Claude Code",
        "pattern": re.compile(r"\bclaude\b"),
        "tool_type": "cli",
        "main_only": False,
        "state_map": "writing",
    },
    {
        "name": "Gemini CLI",
        "pattern": re.compile(r"\bgemini\b"),
        "tool_type": "cli",
        "main_only": False,
        "state_map": "executing",
    },
    {
        "name": "Codex",
        "pattern": re.compile(r"\bcodex\b"),
        "tool_type": "cli",
        "main_only": False,
        "state_map": "executing",
    },
    {
        "name": "OpenCode",
        "pattern": re.compile(r"\bopencode\b"),
        "tool_type": "cli",
        "main_only": False,
        "state_map": "writing",
    },
    {
        "name": "Qwen",
        "pattern": re.compile(r"\bqwen\b"),
        "tool_type": "cli",
        "main_only": False,
        "state_map": "executing",
    },
    {
        "name": "Cursor",
        "pattern": re.compile(r"Cursor\.app/Contents/MacOS/Cursor|Cursor\("),
        "tool_type": "ide",
        "main_only": True,
        "state_map": "writing",
    },
    {
        "name": "Trae",
        "pattern": re.compile(r"Trae CN\.app/Contents/MacOS/Electron"),
        "tool_type": "ide",
        "main_only": True,
        "state_map": "executing",
    },
    {
        "name": "Windsurf",
        "pattern": re.compile(r"Windsurf\.app|windsurf"),
        "tool_type": "ide",
        "main_only": True,
        "state_map": "writing",
    },
    {
        "name": "VS Code",
        "pattern": re.compile(r"Code\.app/Contents/MacOS/Electron"),
        "tool_type": "ide",
        "main_only": True,
        "state_map": "idle",
    },
    {
        "name": "Aider",
        "pattern": re.compile(r"\baider\b"),
        "tool_type": "cli",
        "main_only": False,
        "state_map": "executing",
    },
]


def _load_state() -> dict:
    if OFFICE_STATE_FILE.exists():
        try:
            data = json.loads(OFFICE_STATE_FILE.read_text())
            return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"state": "idle", "detail": "待命中"}


def _save_state(data: dict) -> None:
    try:
        OFFICE_STATE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    except OSError:
        pass


async def _detect_running_tools() -> list[dict]:
    """Detect running AI tools via ps aux and return as agent list."""
    proc = await asyncio.create_subprocess_exec(
        "ps", "aux",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    output = stdout.decode("utf-8", errors="replace")
    lines = output.strip().split("\n")
    if len(lines) < 2:
        return []

    records = []
    for line in lines[1:]:
        parts = line.split(None, 10)
        if len(parts) < 11:
            continue
        records.append({
            "pid": int(parts[1]),
            "cpu": float(parts[2]),
            "mem": float(parts[3]),
            "rss": int(parts[5]),
            "command": parts[10],
        })

    agents = []
    for tool_def in TOOL_DEFINITIONS:
        matching = [r for r in records if tool_def["pattern"].search(r["command"])]
        matching = [r for r in matching if "grep" not in r["command"]]

        if tool_def["main_only"]:
            matching = [
                r for r in matching
                if "Helper" not in r["command"]
                and "Plugin" not in r["command"]
                and "Renderer" not in r["command"]
            ]

        if not matching:
            continue

        for i, proc_info in enumerate(matching):
            agent_id = f"{tool_def['name'].lower().replace(' ', '_')}_{proc_info['pid']}"
            working_dir = await _get_working_dir(proc_info["pid"])
            actual_state = _detect_terminal_state(str(proc_info["pid"]), tool_def["state_map"])
            agents.append({
                "agentId": agent_id,
                "name": _get_agent_name(str(proc_info["pid"]), tool_def["name"], i + 1),
                "isMain": False,
                "state": actual_state,
                "detail": f"PID {proc_info['pid']} | CPU {proc_info['cpu']}%",
                "area": _state_to_area(actual_state),
                "authStatus": "approved",
                "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "summary": _get_agent_summary(str(proc_info["pid"]), proc_info["command"]),
                "sub_agent_count": max(0, len(matching) - 1),
                "model_type": _extract_model(proc_info["command"]),
                "working_dir": working_dir,
            })

    return agents


def _detect_terminal_state(pid_str: str, default_state: str) -> str:
    """Check tmux terminal to detect if agent is idle (at prompt) or needs input."""
    import subprocess as _sp

    # Find tmux session for this agent
    try:
        result = _sp.run(
            ["tmux", "list-sessions", "-F", "#{session_name}"],
            capture_output=True, text=True, timeout=5,
        )
        sessions = result.stdout.strip().split("\n")
        target_session = None
        for s in sessions:
            # Match cc-* sessions that might contain this PID
            if s.startswith("cc-"):
                # Check if this session's main process matches
                try:
                    r = _sp.run(
                        ["tmux", "list-panes", "-t", s, "-F", "#{pane_pid}"],
                        capture_output=True, text=True, timeout=5,
                    )
                    pane_pids = r.stdout.strip().split("\n")
                    if pid_str in pane_pids:
                        target_session = s
                        break
                except Exception:
                    pass
        if not target_session:
            return default_state

        # Capture last 10 lines of terminal
        result = _sp.run(
            ["tmux", "capture-pane", "-t", target_session, "-p", "-S", "-10"],
            capture_output=True, text=True, timeout=5,
        )
        output = result.stdout
    except Exception:
        return default_state

    # Strip ANSI codes
    clean = re.sub(r"\x1b\[[0-9;]*m", "", output)
    lines = [l.rstrip() for l in clean.split("\n") if l.strip()]

    if not lines:
        return default_state

    # Check last 5 lines for prompt indicators
    recent = lines[-5:] if len(lines) >= 5 else lines
    recent_text = "\n".join(recent)

    # Detect needs_input: agent at prompt waiting for user input
    # Claude Code shows "❯" when waiting for input
    # Check if any recent line is a bare prompt character
    for line in recent:
        if re.match(r"^[❯›>]\s*$", line):
            return "needs_input"

    # Detect needs_input: patterns indicating tool is asking user
    needs_input_patterns = [
        r"\(y/n\)",
        r"\[Y/n\]",
        r"\[y/N\]",
        r"approve.*\?",
        r"是否",
        r"确认",
        r"continue.*\?",
        r"press.*enter",
        r"enter to select",
        r"Do you want",
        r"select.*navigate",
        r"Esc to.*cancel",
    ]
    for pattern in needs_input_patterns:
        if re.search(pattern, recent_text, re.IGNORECASE):
            return "needs_input"

    return default_state


def _state_to_area(state: str) -> str:
    mapping = {
        "idle": "breakroom",
        "writing": "writing",
        "researching": "researching",
        "executing": "writing",
        "syncing": "writing",
        "error": "error",
    }
    return mapping.get(state, "breakroom")


def _extract_model(command: str) -> str:
    """从命令行提取模型名称"""
    model_match = re.search(r"--model\s+(\S+)", command)
    if model_match:
        return model_match.group(1)
    return "default"


async def _get_working_dir(pid: int) -> str:
    """获取进程工作目录"""
    try:
        proc = await asyncio.create_subprocess_exec(
            "lsof", "-p", str(pid), "-Fn",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        for line in stdout.decode("utf-8", errors="replace").split("\n"):
            if line.startswith("n"):
                return line[1:]
    except Exception:
        pass
    return ""


def _get_agent_name(pid_str: str, default_tool_name: str, index: int) -> str:
    """Look up saved agent name from state.json, fall back to default."""
    state = _load_state()
    saved = state.get("agent_names", {}).get(pid_str)
    if saved and saved.get("name"):
        return saved["name"]
    return f"{default_tool_name} #{index}"


def _get_agent_summary(pid_str: str, command: str) -> str:
    """Get a short summary of agent activity. Try tmux scrollback, fall back to command."""
    state = _load_state()
    saved = state.get("agent_names", {}).get(pid_str)
    if saved and saved.get("tmux_session"):
        try:
            result = subprocess.run(
                ["tmux", "capture-pane", "-t", saved["tmux_session"], "-p", "-S", "-20"],
                capture_output=True, text=True, timeout=2,
            )
            lines = [l.rstrip() for l in result.stdout.split("\n") if l.strip()]
            if lines:
                # Take last meaningful line (skip empty/common prompt lines)
                for line in reversed(lines):
                    cleaned = re.sub(r'\x1b\[[0-9;]*m', '', line).strip()
                    if cleaned and cleaned not in ('$', '>', '❯', '~'):
                        return cleaned[:120]
        except Exception:
            pass
    return command[:120]


# --- API Endpoints ---


@router.get("/status")
async def get_status():
    """Star-Office-UI compatible status endpoint."""
    state = _load_state()
    return {
        "state": state.get("state", "idle"),
        "detail": state.get("detail", ""),
        "updated_at": state.get("updated_at", ""),
    }


@router.post("/set_state")
async def set_state(request: Request):
    """Star-Office-UI compatible set_state endpoint."""
    body = await request.json()
    state = _load_state()
    state["state"] = body.get("state", "idle")
    state["detail"] = body.get("detail", "")
    state["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save_state(state)
    return {"success": True}


@router.get("/agents")
async def get_agents():
    """Return detected AI tool processes as Star-Office-UI agents."""
    agents = await _detect_running_tools()
    return agents


@router.get("/health")
async def office_health():
    return {"status": "ok"}


@router.get("/yesterday-memo")
async def get_yesterday_memo():
    """返回当天/昨日 agent 活动摘要"""
    import datetime
    today = datetime.date.today()
    yesterday = today - datetime.timedelta(days=1)
    date_str = yesterday.strftime("%Y-%m-%d")

    # 尝试从 state.json 读取保存的 memo
    state = _load_state()
    saved_memo = state.get("memos", {}).get(date_str)
    if saved_memo:
        return {"success": True, "date": date_str, "memo": saved_memo}

    # 动态生成当天摘要
    agents = await _detect_running_tools()
    agent_list = agents if isinstance(agents, list) else agents.get("agents", [])

    if not agent_list:
        memo = "昨日没有活跃的 Agent。"
    else:
        total = len(agent_list)
        state_counts: dict[str, int] = {}
        for a in agent_list:
            s = a.get("state", "unknown")
            state_counts[s] = state_counts.get(s, 0) + 1

        state_labels = {
            "idle": "待命", "writing": "编写", "researching": "研究",
            "executing": "执行", "syncing": "同步", "error": "异常",
        }
        parts = [f"共 {total} 个 Agent 活跃"]
        for s, cnt in state_counts.items():
            label = state_labels.get(s, s)
            parts.append(f"{label} {cnt} 人")

        names = [a.get("name", "?") for a in agent_list[:5]]
        memo = "；".join(parts) + "。参与者: " + "、".join(names)
        if len(agent_list) > 5:
            memo += f" 等{total}人"

    return {"success": True, "date": date_str, "memo": memo}


@router.post("/agents/{agent_id}/send-input")
async def send_agent_input(agent_id: str, request: Request):
    """向 agent 的 tmux 会话发送文本输入"""
    body = await request.json()
    text = body.get("text", "")
    if not text:
        return {"success": False, "error": "empty text"}

    try:
        pid = int(agent_id.rsplit("_", 1)[-1])
    except (ValueError, IndexError):
        return {"success": False, "error": "invalid agent ID"}

    tmux_session = ""
    try:
        proc = await asyncio.create_subprocess_exec(
            "tmux", "list-panes", "-a", "-F", "#{session_name}:#{pane_pid}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        for line in stdout.decode("utf-8", errors="replace").strip().split("\n"):
            parts = line.split(":")
            if len(parts) == 2 and parts[1] == str(pid):
                tmux_session = parts[0]
                break
    except Exception:
        pass

    if not tmux_session:
        return {"success": False, "error": "no tmux session found"}

    try:
        await asyncio.create_subprocess_exec(
            "tmux", "send-keys", "-t", tmux_session, text, "Enter",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/user-data")
async def get_user_data():
    """获取用户持久化数据（kanban 位置、隐藏 agent 等）"""
    state = _load_state()
    return state.get("user_data", {
        "kanban-task-map": {},
        "hiddenGuestIds": [],
    })


@router.post("/user-data")
async def save_user_data(request: Request):
    """保存用户持久化数据"""
    body = await request.json()
    state = _load_state()
    state["user_data"] = body
    _save_state(state)
    return {"success": True}


@router.get("/tokscale-stats")
async def get_tokscale_stats():
    """从 tokscale 获取 token 使用统计（带缓存）"""
    import time as _time
    cache_file = OFFICE_STATE_FILE.parent / ".tokscale_cache.json"
    now = _time.time()

    # Return cached result if fresh (< 60s)
    if cache_file.exists():
        try:
            cache = json.loads(cache_file.read_text())
            if now - cache.get("ts", 0) < 300:
                return {
                    "total_tokens": cache.get("total_tokens", 0),
                    "total_cost": cache.get("total_cost", 0.0),
                    "source": "tokscale-cached",
                }
        except (json.JSONDecodeError, OSError):
            pass

    # Run tokscale in background thread to avoid blocking
    loop = asyncio.get_event_loop()

    def _run_tokscale():
        import subprocess
        proc = subprocess.run(
            ["npx", "tokscale", "models"],
            capture_output=True, text=True, timeout=120,
        )
        return proc.stdout + proc.stderr

    try:
        output = await loop.run_in_executor(None, _run_tokscale)
    except Exception as e:
        return {"total_tokens": 0, "total_cost": 0.0, "source": "tokscale", "error": str(e)}

    # Strip ANSI escape codes
    clean = re.sub(r"\x1b\[[0-9;]*m", "", output)

    total_tokens = 0
    total_cost = 0.0

    # Parse summary line: "Total: 19,948 messages, 1,122,333,014 tokens, $426.38"
    summary_match = re.search(
        r"Total:\s*[\d,]+\s*messages,\s*([\d,]+)\s*tokens,\s*\$([\d,.]+)", clean
    )
    if summary_match:
        total_tokens = int(summary_match.group(1).replace(",", ""))
        total_cost = float(summary_match.group(2).replace(",", ""))
    else:
        # Fallback: parse table row
        for line in clean.split("\n"):
            if "Total" in line and "$" in line:
                dollar_matches = re.findall(r"\$([\d,]+\.?\d*)", line)
                number_matches = re.findall(r"(?<![/M])\b([\d,]{6,})\b", line)
                if number_matches:
                    total_tokens = int(number_matches[0].replace(",", ""))
                if dollar_matches:
                    total_cost = float(dollar_matches[0].replace(",", ""))

    # Cache result
    try:
        cache_file.write_text(json.dumps({
            "ts": now,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
        }))
    except OSError:
        pass

    return {
        "total_tokens": total_tokens,
        "total_cost": total_cost,
        "source": "tokscale",
    }


@router.get("/config/gemini")
async def get_gemini_config():
    return {"configured": False}


@router.post("/config/gemini")
async def set_gemini_config():
    return {"success": False}


@router.get("/assets/generate-rpg-background/poll")
async def poll_background_generation():
    return {"status": "not_configured", "progress": 0}


# --- Process management endpoints ---


@router.post("/processes/claude")
async def create_claude_process(request: Request):
    """通过 tmux 启动新的 Claude Code 进程"""
    body = await request.json()
    working_dir = body.get("working_dir", str(Path.home()))
    name = body.get("name", "")
    system_prompt = body.get("system_prompt", "")

    # Build session name from the provided name or default
    raw_name = name or "claude"
    # Sanitize: only alphanumeric, underscore, dash
    session_name = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_name)
    # Add timestamp suffix to avoid conflicts
    session_name = f"cc-{session_name}-{int(time.time())}"

    # Build claude command
    cmd = ["claude"]
    if system_prompt:
        cmd.extend(["--system-prompt", system_prompt])

    try:
        proc = await asyncio.create_subprocess_exec(
            "tmux", "new-session", "-d", "-s", session_name,
            "-c", working_dir,
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await proc.communicate()

        # Get the PID of the process inside the tmux session
        pid_proc = await asyncio.create_subprocess_exec(
            "tmux", "list-panes", "-t", session_name, "-F", "#{pane_pid}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await pid_proc.communicate()
        pane_pid = stdout.decode().strip().split("\n")[0] if stdout else ""

        # Save agent name mapping to state.json
        if pane_pid and pane_pid.isdigit():
            state = _load_state()
            if "agent_names" not in state:
                state["agent_names"] = {}
            state["agent_names"][str(pane_pid)] = {
                "name": name or f"Claude Code",
                "tmux_session": session_name,
                "working_dir": working_dir,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            _save_state(state)

        return {
            "success": True,
            "agentId": f"claude_code_{pane_pid}",
            "name": name or f"Claude Code #{pane_pid}",
            "pid": int(pane_pid) if pane_pid.isdigit() else None,
            "working_dir": working_dir,
            "tmux_session": session_name,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/tmux/sessions")
async def list_tmux_sessions():
    """列出所有 cc- 开头的 tmux 会话"""
    proc = await asyncio.create_subprocess_exec(
        "tmux", "list-sessions", "-F", "#{session_name}:#{pane_pid}:#{session_created}",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    output = stdout.decode("utf-8", errors="replace").strip()

    sessions = []
    if not output or "no server running" in output.lower():
        return sessions

    for line in output.split("\n"):
        parts = line.split(":")
        if len(parts) >= 3 and parts[0].startswith("cc-"):
            sessions.append({
                "session_name": parts[0],
                "pane_pid": int(parts[1]) if parts[1].isdigit() else None,
                "created": parts[2],
            })

    return sessions


@router.post("/processes/{agent_id}/stop")
async def stop_process(agent_id: str):
    """终止指定进程"""
    try:
        pid = int(agent_id.rsplit("_", 1)[-1])
        os.kill(pid, signal.SIGTERM)
        return {"success": True, "message": f"进程 {pid} 已终止"}
    except ProcessLookupError:
        return {"success": False, "error": "进程不存在"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/agents/{agent_id}/context")
async def get_agent_context(agent_id: str):
    """获取进程详细信息"""
    try:
        pid = int(agent_id.rsplit("_", 1)[-1])
    except (ValueError, IndexError):
        return {"error": "无效的 agent ID"}

    proc = await asyncio.create_subprocess_exec(
        "ps", "-p", str(pid), "-o", "pid,ppid,pcpu,pmem,rss,command",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    output = stdout.decode("utf-8", errors="replace").strip()

    if not output or len(output.split("\n")) < 2:
        return {"error": f"进程 {pid} 不存在", "running": False}

    parts = output.split("\n")[1].split(None, 5)
    working_dir = await _get_working_dir(pid)

    # Check if process is in a tmux session
    tmux_session = ""
    try:
        tmux_proc = await asyncio.create_subprocess_exec(
            "tmux", "list-panes", "-a", "-F", "#{session_name}:#{pane_pid}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        tmux_stdout, _ = await tmux_proc.communicate()
        # Build set of all ancestor PIDs for our target process
        ancestor_pids = {str(pid)}
        try:
            pstree = await asyncio.create_subprocess_exec(
                "ps", "-o", "ppid=", "-p", str(pid),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            ps_out, _ = await pstree.communicate()
            ppid = ps_out.decode().strip()
            # Walk up the process tree a few levels
            for _ in range(5):
                if ppid and ppid != "1":
                    ancestor_pids.add(ppid)
                    pstree2 = await asyncio.create_subprocess_exec(
                        "ps", "-o", "ppid=", "-p", ppid,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    ps_out2, _ = await pstree2.communicate()
                    ppid = ps_out2.decode().strip()
                else:
                    break
        except Exception:
            pass
        for tmux_line in tmux_stdout.decode("utf-8", errors="replace").strip().split("\n"):
            parts_tmux = tmux_line.split(":")
            if len(parts_tmux) == 2 and parts_tmux[1] in ancestor_pids:
                tmux_session = parts_tmux[0]
                break
    except Exception:
        pass

    return {
        "agentId": agent_id,
        "pid": int(parts[0]),
        "ppid": int(parts[1]),
        "cpu": float(parts[2]),
        "mem": float(parts[3]),
        "rss": int(parts[4]),
        "command": parts[5] if len(parts) > 5 else "",
        "working_dir": working_dir,
        "tmux_session": tmux_session,
        "running": True,
    }


@router.get("/agents/{agent_id}/history")
async def get_agent_history(agent_id: str):
    """获取 agent 的 tmux 会话历史（滚动缓冲区内容）"""
    try:
        pid = int(agent_id.rsplit("_", 1)[-1])
    except (ValueError, IndexError):
        return {"lines": [], "total": 0, "error": "无效的 agent ID"}

    # 获取 tmux session 名称
    tmux_session = ""
    try:
        tmux_proc = await asyncio.create_subprocess_exec(
            "tmux", "list-panes", "-a", "-F", "#{session_name}:#{pane_pid}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        tmux_stdout, _ = await tmux_proc.communicate()
        # Build ancestor PIDs set
        ancestor_pids = {str(pid)}
        try:
            pstree = await asyncio.create_subprocess_exec(
                "ps", "-o", "ppid=", "-p", str(pid),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            ps_out, _ = await pstree.communicate()
            ppid = ps_out.decode().strip()
            for _ in range(5):
                if ppid and ppid != "1":
                    ancestor_pids.add(ppid)
                    pstree2 = await asyncio.create_subprocess_exec(
                        "ps", "-o", "ppid=", "-p", ppid,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    ps_out2, _ = await pstree2.communicate()
                    ppid = ps_out2.decode().strip()
                else:
                    break
        except Exception:
            pass
        for tmux_line in tmux_stdout.decode("utf-8", errors="replace").strip().split("\n"):
            parts = tmux_line.split(":")
            if len(parts) == 2 and parts[1] in ancestor_pids:
                tmux_session = parts[0]
                break
    except Exception:
        pass

    if not tmux_session:
        return {"lines": [], "total": 0, "error": "未找到 tmux 会话"}

    # 抓取滚动缓冲区
    try:
        cap_proc = await asyncio.create_subprocess_exec(
            "tmux", "capture-pane", "-t", tmux_session, "-p", "-S", "-5000",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await cap_proc.communicate()
        raw = stdout.decode("utf-8", errors="replace")
    except Exception as e:
        return {"lines": [], "total": 0, "error": str(e)}

    # 清洗 ANSI 转义码
    ansi_re = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]|\x1b\].*?\x07|\x1b\[.*?[a-zA-Z]")
    clean = ansi_re.sub("", raw)

    # 按行分割，过滤空行
    lines = [line.rstrip() for line in clean.split("\n")]
    # 去掉尾部连续空行
    while lines and not lines[-1]:
        lines.pop()

    return {"lines": lines, "total": len(lines), "session": tmux_session}


# --- WebSocket terminal endpoint ---


@router.websocket("/ws/terminal/{session_name}")
async def terminal_ws(websocket: WebSocket, session_name: str):
    """WebSocket 终端 - 连接到 tmux 会话"""
    import json as _json

    await websocket.accept()

    # Validate session name
    if not session_name.startswith("cc-"):
        await websocket.close(code=4000, reason="Invalid session")
        return

    # Verify tmux session exists
    check = await asyncio.create_subprocess_exec(
        "tmux", "has-session", "-t", session_name,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    await check.communicate()
    if check.returncode != 0:
        await websocket.send_text(_json.dumps({"type": "error", "message": f"tmux 会话 {session_name} 不存在"}))
        await websocket.close()
        return

    # Create PTY
    master_fd, slave_fd = pty.openpty()

    # Set initial terminal size (24 rows, 80 cols)
    winsize = struct.pack("HHHH", 24, 80, 0, 0)
    fcntl.ioctl(slave_fd, termios.TIOCSWINSZ, winsize)

    # Start tmux attach in the PTY
    env = dict(os.environ)
    env["TERM"] = "xterm-256color"
    env.pop("TMUX", None)  # Remove TMUX var to allow attaching

    proc = await asyncio.create_subprocess_exec(
        "tmux", "attach", "-t", session_name,
        stdin=slave_fd,
        stdout=slave_fd,
        stderr=slave_fd,
        env=env,
    )
    os.close(slave_fd)

    # Set master_fd to non-blocking
    flags = fcntl.fcntl(master_fd, fcntl.F_GETFL)
    fcntl.fcntl(master_fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)

    async def read_from_pty():
        """Read output from PTY and send to WebSocket"""
        try:
            while True:
                try:
                    data = os.read(master_fd, 4096)
                    if not data:
                        break
                    await websocket.send_bytes(data)
                except BlockingIOError:
                    await asyncio.sleep(0.02)
                except OSError:
                    break
        except Exception:
            pass

    async def write_to_pty():
        """Read from WebSocket and write to PTY"""
        try:
            while True:
                msg = await websocket.receive()
                if "bytes" in msg and msg["bytes"]:
                    os.write(master_fd, msg["bytes"])
                elif "text" in msg and msg["text"]:
                    try:
                        data = _json.loads(msg["text"])
                        if data.get("type") == "resize":
                            rows = data.get("rows", 24)
                            cols = data.get("cols", 80)
                            winsize = struct.pack("HHHH", rows, cols, 0, 0)
                            fcntl.ioctl(master_fd, termios.TIOCSWINSZ, winsize)
                    except (_json.JSONDecodeError, KeyError, struct.error):
                        # Not JSON, treat as raw text input
                        os.write(master_fd, msg["text"].encode("utf-8"))
        except Exception:
            pass

    try:
        await asyncio.gather(read_from_pty(), write_to_pty())
    finally:
        try:
            os.close(master_fd)
        except OSError:
            pass
        try:
            proc.terminate()
            await proc.wait()
        except Exception:
            pass
