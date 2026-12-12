from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import auth
from app.db.database import engine, get_session
from app.web import admin_order_pages, admin_pages, auth_pages, checkout_pages, pages
from app.web.templating import BASE_DIR, templates


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="DROP", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(auth.router)
app.include_router(pages.router)
app.include_router(auth_pages.router)
app.include_router(admin_pages.router)
app.include_router(admin_order_pages.router)
app.include_router(checkout_pages.router)


@app.exception_handler(StarletteHTTPException)
async def error_page(request: Request, exc: StarletteHTTPException):
    is_page = not request.url.path.startswith(("/api", "/static"))
    if is_page and exc.status_code in (403, 404):
        return templates.TemplateResponse(
            request, "error.html", {"status_code": exc.status_code}, status_code=exc.status_code
        )
    return await http_exception_handler(request, exc)


@app.get("/health")
async def health(session: AsyncSession = Depends(get_session)):
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
