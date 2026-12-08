# Builds the app: startup, the passphrase gate, health, login, and the web app when it is built.
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from api import db, health, passphrase, settings
from api.agent import store as asks
from api.agent.log_routes import debug as debug_router
from api.agent.routes import router as note_router
from api.changes.routes import router as versions_router
from api.checks.routes import router as checks_router
from api.compare.routes import router as compare_router
from api.errors import AppError, error_response, handle_app_error
from api.follow.routes import router as follow_router
from api.notes import store as notes
from api.notes.routes import router as notes_router
from api.runs import schemas
from api.runs.routes import held as held_router
from api.runs.routes import router as runs_router
from api.tables.routes import router as tables_router
from api.visuals.routes import router as visuals_router

WEB_DIST = Path(__file__).parent.parent / "web" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    db.open_pool()
    db.migrate()
    _recover()
    yield
    db.close_pool()


def _recover() -> None:
    """Startup: the note exists, and anything that was running when the service stopped is over."""
    with db.connection() as conn:
        notes.ensure(conn, settings.NOTE_ID)
        asks.fail_running(conn)
    schemas.recover()
    schemas.drop_unread_inputs()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_exception_handler(AppError, handle_app_error)
app.include_router(tables_router)
app.include_router(held_router)
app.include_router(notes_router)
app.include_router(note_router)
app.include_router(debug_router)
app.include_router(runs_router)
app.include_router(compare_router)
app.include_router(visuals_router)
app.include_router(follow_router)
app.include_router(versions_router)
app.include_router(checks_router)


@app.middleware("http")
async def require_passphrase(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    path = request.url.path
    if path.startswith(("/api/", "/debug/")) and path not in settings.OPEN_PATHS:
        cookie = request.cookies.get(settings.SESSION_COOKIE)
        if not passphrase.session_valid(cookie, settings.APP_PASSPHRASE):
            return error_response(AppError("passphrase", "Enter the passphrase to use this app."))
    return await call_next(request)


@app.get("/api/health")
def get_health() -> JSONResponse:
    report = health.check()
    return JSONResponse(report, status_code=200 if report["ok"] else 503)


class Login(BaseModel):
    passphrase: str


@app.post("/api/login")
def post_login(body: Login, request: Request) -> JSONResponse:
    if not passphrase.matches(body.passphrase, settings.APP_PASSPHRASE):
        return error_response(AppError("passphrase", "That is not the passphrase."))
    response = JSONResponse({"ok": True})
    response.set_cookie(
        settings.SESSION_COOKIE,
        passphrase.session_token(settings.APP_PASSPHRASE),
        max_age=settings.SESSION_MAX_AGE_S,
        httponly=True,
        samesite="lax",
        secure=request.headers.get("x-forwarded-proto") == "https",
    )
    return response


# The web app arrives in M1. Until web/dist exists the service is the API alone.
if WEB_DIST.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
