from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass

from fastapi import APIRouter

from app.schemas.api import ToolStatusResponse, ToolProcessResponse

router = APIRouter(prefix="/api/tools", tags=["tools"])


@dataclass
class ToolDefinition:
    name: str
    pattern: re.Pattern
    tool_type: str  # "cli" | "ide"
    # 如果为 True，只匹配主进程（排除 Helper/Plugin/Renderer 子进程）
    main_only: bool = False


TOOL_DEFINITIONS = [
    ToolDefinition(
        name="Claude Code",
        pattern=re.compile(r"\bclaude\b"),
        tool_type="cli",
        main_only=False,
    ),
    ToolDefinition(
        name="Trae",
        pattern=re.compile(r"Trae CN\.app/Contents/MacOS/Electron"),
        tool_type="ide",
        main_only=True,
    ),
    ToolDefinition(
        name="Cursor",
        pattern=re.compile(r"Cursor\.app/Contents/MacOS/Cursor"),
        tool_type="ide",
        main_only=True,
    ),
    ToolDefinition(
        name="Windsurf",
        pattern=re.compile(r"Windsurf\.app|windsurf"),
        tool_type="ide",
        main_only=True,
    ),
    ToolDefinition(
        name="VS Code",
        pattern=re.compile(r"Code\.app/Contents/MacOS/Electron"),
        tool_type="ide",
        main_only=True,
    ),
    ToolDefinition(
        name="Aider",
        pattern=re.compile(r"\baider\b"),
        tool_type="cli",
        main_only=False,
    ),
]


def parse_ps_output(output: str) -> list[dict]:
    """Parse `ps aux` output into structured records."""
    lines = output.strip().split("\n")
    if len(lines) < 2:
        return []

    records = []
    for line in lines[1:]:  # Skip header
        parts = line.split(None, 10)
        if len(parts) < 11:
            continue
        records.append({
            "user": parts[0],
            "pid": int(parts[1]),
            "cpu_percent": float(parts[2]),
            "mem_percent": float(parts[3]),
            "vsz": int(parts[4]),
            "rss": int(parts[5]),
            "start": parts[8],
            "time": parts[9],
            "command": parts[10],
        })
    return records


@router.get("/status", response_model=list[ToolStatusResponse])
async def get_tools_status():
    proc = await asyncio.create_subprocess_exec(
        "ps", "aux",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    output = stdout.decode("utf-8", errors="replace")
    records = parse_ps_output(output)

    tools: list[ToolStatusResponse] = []
    for tool_def in TOOL_DEFINITIONS:
        matching = [r for r in records if tool_def.pattern.search(r["command"])]

        # 排除 grep 自身
        matching = [r for r in matching if "grep" not in r["command"]]

        # 如果 main_only，过滤掉 Helper/Plugin/Renderer 子进程
        if tool_def.main_only:
            matching = [
                r for r in matching
                if "Helper" not in r["command"]
                and "Plugin" not in r["command"]
                and "Renderer" not in r["command"]
            ]

        if not matching:
            continue

        processes = [
            ToolProcessResponse(
                pid=r["pid"],
                cpu_percent=round(r["cpu_percent"], 1),
                memory_mb=round(r["rss"] / 1024, 1),
                uptime=r["time"],
            )
            for r in matching
        ]

        tools.append(ToolStatusResponse(
            name=tool_def.name,
            type=tool_def.tool_type,
            status="running",
            instances=len(matching),
            processes=processes,
        ))

    return tools
