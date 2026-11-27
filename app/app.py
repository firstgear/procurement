"""
FastAPI entry point for the next-gen IT-procurement app.

Serves the JSON API under /api and the built React SPA (frontend/dist) for
everything else. Runs locally (`uvicorn app:app`) and, unchanged, inside
Databricks Apps (see resources/app.yml) — only the data provider switches (see config.py).
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.requests import Request

from server import config
from server.routes import router

app = FastAPI(title=config.APP_TITLE)

# During local frontend dev (vite on :5173) allow cross-origin calls to the API.
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

app.include_router(router)


@app.get("/api/config")
def app_config():
    return {"title": config.APP_TITLE, "company_name": config.COMPANY_NAME,
            "total_label": config.TOTAL_LABEL, "backend": config.DATA_BACKEND}


# ---- static SPA (only mounted once the frontend has been built) ----
DIST = config.FRONTEND_DIST
if (DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/{full_path:path}")
def spa(full_path: str, request: Request):
    """SPA fallback: serve index.html for any non-API path."""
    index = DIST / "index.html"
    if index.exists():
        return FileResponse(index)
    return {
        "message": "Frontend not built yet. Run `npm install && npm run build` in app/frontend.",
        "api_docs": str(request.base_url) + "docs",
    }
