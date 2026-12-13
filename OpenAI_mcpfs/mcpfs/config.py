from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


@dataclass(frozen=True)
class ServerConfig:
    name: str
    command: list[str]
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    # None means every tool; otherwise only these tools are listed and callable.
    allow_tools: frozenset[str] | None = None


def safe_name(value: str) -> str:
    """Make a server-supplied name safe to use as a single path component."""
    cleaned = re.sub(r"[^A-Za-z0-9_.-]", "_", value).lstrip(".") or "_"
    return cleaned[:100]


def load_config(path: Path) -> dict[str, ServerConfig]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    servers: dict[str, ServerConfig] = {}
    for name, raw in (data.get("servers") or {}).items():
        if not _NAME.match(name):
            raise ValueError(f"invalid server name: {name!r}")
        command = raw.get("command")
        if not (isinstance(command, list) and command
                and all(isinstance(c, str) for c in command)):
            raise ValueError(f"server {name}: 'command' must be a non-empty string list")
        allow = raw.get("allow_tools")
        servers[name] = ServerConfig(
            name=name,
            command=command,
            env={str(k): str(v) for k, v in (raw.get("env") or {}).items()},
            cwd=raw.get("cwd"),
            allow_tools=frozenset(allow) if allow is not None else None,
        )
    if not servers:
        raise ValueError("config defines no servers")
    return servers
