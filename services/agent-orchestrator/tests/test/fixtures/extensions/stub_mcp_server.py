"""Minimal stdio MCP stub for the M-014 acceptance oracle (never product code).

Line-delimited JSON on stdin/stdout. Supported requests:
``initialize`` (handshake; the health tool), ``tools/list``, ``ping``, ``env``
(returns the requested keys) and ``crash`` (exit non-zero).

Env knobs, all supplied by the test through a declared ``env://`` ref:
``STUB_NAME``, ``STUB_TOOLS`` (JSON list), ``STUB_SPAWN_LEDGER`` (append one pid
per start), ``STUB_ENV_DUMP`` (write the child's own environment at startup),
``STUB_FAIL_AFTER_INIT`` (exit right after the handshake — restart-cap tests).
"""
from __future__ import annotations

import json
import os
import sys


def _dump_environment() -> None:
    target = os.environ.get("STUB_ENV_DUMP")
    if not target:
        return
    payload = {
        "has_orch_token": "QA_ORCH_TOKEN" in os.environ,
        "has_provider_key": "OPENAI_API_KEY" in os.environ,
        "has_path": bool(os.environ.get("PATH")),
        "keys": sorted(os.environ),
    }
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)


def _ledger() -> None:
    target = os.environ.get("STUB_SPAWN_LEDGER")
    if not target:
        return
    with open(target, "a", encoding="utf-8") as handle:
        handle.write(f"{os.getpid()}\n")


def main() -> int:
    _dump_environment()
    _ledger()
    name = os.environ.get("STUB_NAME", "stub")
    tools = json.loads(os.environ.get("STUB_TOOLS", '["ping"]'))
    fail_after_init = os.environ.get("STUB_FAIL_AFTER_INIT", "") not in ("", "0")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = request.get("method")
        ident = request.get("id")
        if method == "initialize":
            reply = {
                "id": ident,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": name, "version": "1.0.0"},
                    "capabilities": {"tools": {}},
                },
            }
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
            if fail_after_init:
                return 3
            continue
        if method == "tools/list":
            reply = {
                "id": ident,
                "result": {
                    "tools": [
                        {"name": tool, "description": f"stub tool {tool}"} for tool in tools
                    ]
                },
            }
        elif method == "env":
            reply = {
                "id": ident,
                "result": {key: os.environ.get(key) for key in request.get("keys") or []},
            }
        elif method == "crash":
            return 3
        else:
            reply = {"id": ident, "error": {"code": -32601, "message": "unknown method"}}
        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
