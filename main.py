"""Linglong: voice review of Anki cards in ChatGPT, synced with AnkiWeb.

Routes
  GET  /              setup page
  POST /api/connect   AnkiWeb login -> personal MCP connector URL
  POST /mcp/{token}   MCP endpoint for ChatGPT
"""
from __future__ import annotations

import html
import json

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from anki_voice.mcp import handle_body
from anki_voice.page import PAGE
from anki_voice.prompt import INSTRUCTIONS
from anki_voice.store import Creds, UserError, login

app = FastAPI(title="Linglong", docs_url=None, redoc_url=None, openapi_url=None)


def _base_url(request: Request) -> str:
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "localhost")
    local = host.startswith(("localhost", "127.0.0.1"))
    proto = request.headers.get("x-forwarded-proto") or ("http" if local else "https")
    return f"{proto}://{host}"


# Photos live in public/ (Vercel serves that folder as static files). Set these to the
# file names once the photos are added; None shows the drawn fallback.
HERO_PHOTO: str | None = "/background.jpg"
PORTRAIT_PHOTO: str | None = None  # e.g. "/linglong.jpg"

PORTRAIT_FALLBACK = (
    '<figure class="polaroid"><div class="fallback">Out on a nap.<br>Back at a 5.</div>'
    "<figcaption>Linglong, probably</figcaption></figure>"
)


def _render_page() -> str:
    portrait = (
        f'<figure class="polaroid"><img src="{PORTRAIT_PHOTO}" alt="Ling Long">'
        "<figcaption>Linglong</figcaption></figure>"
        if PORTRAIT_PHOTO
        else PORTRAIT_FALLBACK
    )
    return (
        PAGE.replace("{{PROMPT}}", html.escape(INSTRUCTIONS))
        .replace("{{HERO_BG}}", f'url("{HERO_PHOTO}")' if HERO_PHOTO else "none")
        .replace("{{PORTRAIT}}", portrait)
        .replace("{{HERO_CLASS}}", "photo" if HERO_PHOTO else "")
    )


@app.get("/", response_class=HTMLResponse)
def setup_page() -> str:
    return _render_page()


class ConnectBody(BaseModel):
    username: str
    password: str
    endpoint: str | None = None


@app.post("/api/connect")
def connect(body: ConnectBody, request: Request):
    try:
        creds = login(body.username.strip(), body.password, (body.endpoint or "").strip() or None)
    except UserError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    return {"mcp_url": f"{_base_url(request)}/mcp/{creds.to_token()}"}


@app.post("/mcp/{token}")
async def mcp(token: str, request: Request):
    try:
        creds = Creds.from_token(token)
    except UserError as e:
        return JSONResponse({"error": str(e)}, status_code=404)
    try:
        body = json.loads(await request.body())
    except ValueError:
        return JSONResponse(
            {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
            status_code=400,
        )
    # Tool calls block on sync; run them off the event loop.
    reply = await run_in_threadpool(handle_body, creds, body)
    if reply is None:
        return Response(status_code=202)
    return JSONResponse(reply)


@app.api_route("/mcp/{token}", methods=["GET", "DELETE"])
def mcp_no_stream(token: str):
    # Stateless server: no SSE stream, no sessions to delete.
    return Response(status_code=405, headers={"Allow": "POST"})


@app.get("/{name}.jpg")
def public_jpg(name: str):
    # Vercel serves public/ from its CDN; this route only matters for local runs.
    from pathlib import Path
    from fastapi.responses import FileResponse
    f = Path(__file__).parent / "public" / f"{Path(name).name}.jpg"
    return FileResponse(f) if f.is_file() else Response(status_code=404)


@app.get("/api/health")
def health():
    return {"ok": True}
