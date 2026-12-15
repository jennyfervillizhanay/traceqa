import logging
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .auth import router as auth_router
from .config import settings
from .db import engine
from .imports import router as imports_router
from .reports import router as reports_router
from .resources import router as resources_router

app = FastAPI(
    title="TraceQA API", version="0.1.0", docs_url=None, redoc_url=None, openapi_url="/api/openapi.json"
)
app.mount(
    "/api/docs-assets",
    StaticFiles(directory=Path(__file__).resolve().parents[1] / "assets/swagger"),
    name="docs-assets",
)


@app.get("/api/docs", include_in_schema=False)
def api_docs(request: Request):
    html = get_swagger_ui_html(
        openapi_url="/api/openapi.json",
        title="TraceQA API",
        swagger_js_url="/api/docs-assets/swagger-ui-bundle.js",
        swagger_css_url="/api/docs-assets/swagger-ui.css",
        swagger_favicon_url="/api/docs-assets/favicon.png",
        swagger_ui_parameters={"supportedSubmitMethods": []},
    ).body.decode()
    return HTMLResponse(html.replace("<script>", f'<script nonce="{request.state.csp_nonce}">'))


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.allowed_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        size = 0

        async def limited():
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > settings.max_upload_bytes:
                from starlette.exceptions import HTTPException

                raise HTTPException(413, "El archivo supera el límite de 2 MB.")
            return message

        await self.app(scope, limited, send)


app.add_middleware(BodyLimit)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request.state.csp_nonce = secrets.token_urlsafe(24)
    origin = request.headers.get("origin")
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and origin
        and origin not in (settings.allowed_origin, "http://127.0.0.1:5194")
    ):
        return JSONResponse({"detail": "Origen no autorizado."}, status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
            "Cache-Control": "no-store",
        }
    )
    if request.url.path == "/api/docs":
        response.headers["Content-Security-Policy"] = (
            f"default-src 'self'; script-src 'self' 'nonce-{request.state.csp_nonce}'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
        )
    return response


@app.exception_handler(Exception)
async def unexpected(request: Request, exc: Exception):
    logging.getLogger("traceqa").error("Unhandled %s on %s", type(exc).__name__, request.url.path)
    return JSONResponse(
        {"detail": "No se ha podido completar la operación. Inténtalo de nuevo."}, status_code=500
    )


@app.get("/api/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "database": engine.dialect.name}


app.include_router(auth_router)
app.include_router(imports_router)
app.include_router(reports_router)
app.include_router(resources_router)
