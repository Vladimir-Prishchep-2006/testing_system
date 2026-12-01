from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import models  # noqa: F401  (регистрирует таблицы в Base.metadata)
from .database import Base, SessionLocal, engine
from .routers import attempts, auth, cart, catalog, leaderboard, orders, reviews
from .seed import seed

from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException
from .i18n import pick_language, translate

BASE_DIR = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # создаёт таблицы, если их ещё нет
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="Система онлайн-тестирования и оценки результатов", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")
@app.exception_handler(StarletteHTTPException)
async def translated_http_exception(request: Request, exc: StarletteHTTPException):
    """Переводит текст ошибки на язык из заголовка Accept-Language."""
    lang = pick_language(request.headers.get("accept-language"))
    exc.detail = translate(str(exc.detail), lang)
    return await http_exception_handler(request, exc)
for router in (auth.router, catalog.router, cart.router, orders.router, attempts.router, reviews.router,
               leaderboard.router):
    app.include_router(router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def page_catalog(request: Request):
    return templates.TemplateResponse(request, "catalog.html")


@app.get("/tests/{test_id}", include_in_schema=False)
def page_test(request: Request, test_id: int):
    return templates.TemplateResponse(request, "test.html", {"test_id": test_id})

@app.get("/login", include_in_schema=False)
def page_login(request: Request):
    return templates.TemplateResponse(request, "auth.html")

@app.get("/cart", include_in_schema=False)
def page_cart(request: Request):
    return templates.TemplateResponse(request, "cart.html")

@app.get("/profile", include_in_schema=False)
def page_profile(request: Request):
    return templates.TemplateResponse(request, "profile.html")


@app.get("/leaderboard", include_in_schema=False)
def page_leaderboard(request: Request):
    return templates.TemplateResponse(request, "leaderboard.html")