"""Minimal MCP server over Streamable HTTP (JSON responses, stateless).

Hand-rolled instead of using the SDK's session manager because serverless
functions can't hold sessions or SSE streams; a tools-only server needs just
initialize, tools/list, tools/call and ping.
"""
from __future__ import annotations

import json
import logging
import traceback
from typing import Any

from .prompt import INSTRUCTIONS
from .store import Creds, UserError, get_user
from .tools import HANDLERS, TOOLS

log = logging.getLogger("anki_voice")

SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
SERVER_INFO = {"name": "linglong-anki", "title": "Linglong (Anki voice review)", "version": "0.1.0"}


def _result(id_: Any, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def _call_tool(creds: Creds, name: str, args: dict) -> dict:
    handler = HANDLERS.get(name)
    if handler is None:
        return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}
    user = get_user(creds)
    try:
        with user.lock:
            out = handler(user, **(args or {}))
    except UserError as e:
        return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    except TypeError as e:
        return {"content": [{"type": "text", "text": f"Bad arguments: {e}"}], "isError": True}
    except Exception as e:  # unexpected: log, report briefly
        log.error("tool %s failed: %s", name, traceback.format_exc())
        return {"content": [{"type": "text", "text": f"Server error: {e}"}], "isError": True}
    return {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "structuredContent": out}


def handle_message(creds: Creds, msg: dict) -> dict | None:
    """Handle one JSON-RPC message. Returns None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Invalid Request")
    method, id_ = msg.get("method"), msg.get("id")
    params = msg.get("params") or {}
    if id_ is None:  # notification (e.g. notifications/initialized)
        return None
    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[1]
        return _result(
            id_,
            {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
                "instructions": INSTRUCTIONS,
            },
        )
    if method == "ping":
        return _result(id_, {})
    if method == "tools/list":
        return _result(id_, {"tools": TOOLS})
    if method == "tools/call":
        return _result(id_, _call_tool(creds, params.get("name"), params.get("arguments") or {}))
    if method in ("resources/list", "prompts/list"):
        return _result(id_, {method.split("/")[0]: []})
    return _error(id_, -32601, f"Method not found: {method}")


def handle_body(creds: Creds, body: Any) -> Any:
    if isinstance(body, list):
        replies = [r for r in (handle_message(creds, m) for m in body) if r is not None]
        return replies or None
    return handle_message(creds, body)
