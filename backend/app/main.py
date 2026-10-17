import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy import text
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import engine

log = logging.getLogger("strivx")
logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # provider URLs can contain client IPs


def error(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        {
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", ""),
            }
        },
        status_code=status,
    )


def create_app() -> FastAPI:
    config = settings()
    from app.providers.ai.factory import get_provider

    get_provider()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        from app.reconciliation import reconcile_loop

        task = asyncio.create_task(reconcile_loop())
        application.state.reconciliation_task = task
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(
        lifespan=lifespan,
        title=f"{config.brand} API",
        docs_url="/docs" if config.app_env != "production" else None,
        redoc_url=None,
        openapi_url="/openapi.json" if config.app_env != "production" else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token", "Idempotency-Key"],
    )

    from app.body_limit import DraftBodyLimit

    app.add_middleware(DraftBodyLimit)

    @app.middleware("http")
    async def headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = uuid.uuid4().hex
        started = time.monotonic()
        try:
            response = await call_next(request)
        except Exception:
            # Never emit exception messages/tracebacks containing input or provider bodies.
            response = error(request, 500, "internal_error", "The request could not be completed.")
        response.headers.update(
            {
                "X-Request-ID": request.state.request_id,
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
                "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self'; style-src-attr 'unsafe-inline'; script-src 'self' https://challenges.cloudflare.com; frame-src https://challenges.cloudflare.com; connect-src 'self' https://challenges.cloudflare.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
                "Cache-Control": "no-store",
            }
        )
        if config.app_env == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if request.url.path.startswith("/r/"):
            response.headers["X-Robots-Tag"] = "noindex"
        log.info(
            json.dumps(
                {
                    "request_id": request.state.request_id,
                    "status": response.status_code,
                    "duration_ms": round((time.monotonic() - started) * 1000),
                }
            )
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error(request, 422, "invalid_input", "Check the submitted fields.")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        response = error(
            request,
            exc.status_code,
            str(exc.detail) if isinstance(exc.detail, str) else "request_failed",
            "The request could not be completed.",
        )
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    def ready() -> dict[str, str]:
        with engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready"}

    from app.admin_routes import router as admin_router
    from app.auth_routes import router as auth_router
    from app.draft_routes import router as draft_router
    from app.public_routes import router as public_router
    from app.qr_routes import router as qr_router

    app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(public_router)
    app.include_router(qr_router)
    app.include_router(draft_router)
    from app.billing_routes import router as billing_router
    from app.dashboard_routes import router as dashboard_router

    app.include_router(billing_router)
    app.include_router(dashboard_router)
    from app.seo_routes import router as seo_router

    app.include_router(seo_router)
    from app.sector_routes import router as sector_router

    app.include_router(sector_router)
    from app.referral_routes import router as referral_router

    app.include_router(referral_router)

    return app


app = create_app()
