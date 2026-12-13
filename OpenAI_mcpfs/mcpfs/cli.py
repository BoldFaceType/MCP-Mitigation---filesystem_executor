from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .client import McpError, StdioClient
from .config import load_config
from .render import sync


def _arguments(raw: list[str]) -> dict:
    text = " ".join(raw).strip() or (sys.stdin.read().strip() if not sys.stdin.isatty() else "")
    value = json.loads(text) if text else {}
    if not isinstance(value, dict):
        raise ValueError("tool arguments must be a JSON object")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mcpfs", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_sync = sub.add_parser("sync", help="render servers' tools as docs + scripts")
    p_sync.add_argument("--config", required=True, type=Path)
    p_sync.add_argument("--out", required=True, type=Path)
    p_call = sub.add_parser("call", help="call one tool with JSON arguments")
    p_call.add_argument("--config", required=True, type=Path)
    p_call.add_argument("server")
    p_call.add_argument("tool")
    p_call.add_argument("args", nargs="*", help="JSON object (or read from stdin)")
    ns = parser.parse_args(argv)

    try:
        servers = load_config(ns.config)
        if ns.cmd == "sync":
            for name, count in sync(ns.config, servers, ns.out).items():
                print(f"{name}: {count} tool(s)")
            return 0
        server = servers.get(ns.server)
        if server is None:
            raise ValueError(f"unknown server: {ns.server}")
        if server.allow_tools is not None and ns.tool not in server.allow_tools:
            raise ValueError(f"tool not allowed: {ns.tool}")
        with StdioClient(server.command, server.env, server.cwd) as client:
            result = client.call_tool(ns.tool, _arguments(ns.args))
        for block in result.get("content", []):
            print(block.get("text") if block.get("type") == "text" else json.dumps(block))
        return 1 if result.get("isError") else 0
    except (McpError, ValueError, OSError) as exc:
        print(f"mcpfs: {exc}", file=sys.stderr)
        return 2
