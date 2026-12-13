"""Render MCP tools as a directory tree of Markdown docs and executable scripts."""

from __future__ import annotations

import json
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any

from .client import StdioClient
from .config import ServerConfig, safe_name


def visible_tools(server: ServerConfig, tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if server.allow_tools is None:
        return tools
    return [t for t in tools if t.get("name") in server.allow_tools]


def tool_doc(server: str, tool: dict[str, Any]) -> str:
    schema = json.dumps(tool.get("inputSchema") or {}, indent=2, sort_keys=True)
    return (
        f"# {server}/{tool['name']}\n\n"
        f"{tool.get('description') or '(no description)'}\n\n"
        f"## Input schema\n\n```json\n{schema}\n```\n\n"
        f"## Usage\n\n```sh\n./{safe_name(tool['name'])} '{{\"key\": \"value\"}}'\n```\n"
    )


def tool_script(config_path: Path, server: str, tool: str) -> str:
    cmd = [sys.executable, "-m", "mcpfs", "call", "--config", str(config_path),
           server, tool]
    pkg_parent = shlex.quote(str(Path(__file__).resolve().parent.parent))
    return (f"#!/bin/sh\nPYTHONPATH={pkg_parent}${{PYTHONPATH:+:$PYTHONPATH}} "
            f"exec {shlex.join(cmd)} \"$@\"\n")


def render_server(out: Path, config_path: Path, server: ServerConfig,
                  tools: list[dict[str, Any]]) -> int:
    root = out / safe_name(server.name)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    index = [f"# {server.name}\n", f"{len(tools)} tool(s). Read `<tool>.md`, run `<tool>`.\n"]
    seen: set[str] = set()
    for tool in tools:
        fname = safe_name(str(tool["name"]))
        if fname in seen or fname == "README.md":
            continue
        seen.add(fname)
        (root / f"{fname}.md").write_text(tool_doc(server.name, tool), encoding="utf-8")
        script = root / fname
        script.write_text(tool_script(config_path, server.name, tool["name"]),
                          encoding="utf-8")
        script.chmod(0o755)
        first = (tool.get("description") or "").strip().splitlines()[:1]
        index.append(f"- `{fname}` - {first[0] if first else ''}")
    (root / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    return len(seen)


def sync(config_path: Path, servers: dict[str, ServerConfig], out: Path) -> dict[str, int]:
    config_path = config_path.resolve()
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for server in servers.values():
        with StdioClient(server.command, server.env, server.cwd) as client:
            tools = visible_tools(server, client.list_tools())
        counts[server.name] = render_server(out, config_path, server, tools)
    return counts
