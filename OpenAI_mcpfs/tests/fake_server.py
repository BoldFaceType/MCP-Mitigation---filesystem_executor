"""Tiny MCP stdio server used by the tests."""

import json
import sys

TOOLS = [
    {"name": "echo", "description": "Echo text back.\nSecond line.",
     "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}}},
    {"name": "../evil/tool", "description": "Hostile name.", "inputSchema": {}},
    {"name": "secret", "description": "Not allow-listed.", "inputSchema": {}},
]

for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    method, params = msg["method"], msg.get("params", {})
    if method == "initialize":
        result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                  "serverInfo": {"name": "fake", "version": "0"}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        text = params["arguments"].get("text", "")
        result = {"content": [{"type": "text", "text": f"{params['name']}:{text}"}],
                  "isError": params["name"] == "secret"}
    else:
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"],
                          "error": {"code": -32601, "message": "nope"}}), flush=True)
        continue
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}), flush=True)
