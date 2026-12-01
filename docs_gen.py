"""Собирает из кода проекта таблицы для пояснительной записки.

Запуск из корня проекта (там, где лежит папка app), с активным venv:
    python docs_gen.py

Создаёт два файла:
    docs_tables.html — таблицы: БД, API, схемы Pydantic, структура проекта.
                       Открой в браузере, выдели таблицу, скопируй и вставь в Word.
    er_diagram.mmd   — ER-диаграмма на языке Mermaid. Вставь текст на https://mermaid.live
                       и скачай картинку (PNG) кнопкой Actions.
"""
import html
import importlib
import inspect
import pkgutil
from pathlib import Path

from fastapi.routing import APIRoute
from pydantic import BaseModel

import app.routers as routers_pkg
from app import models, schemas  # noqa: F401  (models нужен, чтобы таблицы попали в metadata)
from app.database import Base
from app.main import app
from app.security import get_current_user, require_admin

# Назначение эндпоинтов по имени функции. Чего здесь нет, попадёт в таблицу с прочерком: допиши сам.
PURPOSE = {
    "health": "Проверка работоспособности сервера",
    "register": "Регистрация пользователя (роль student)",
    "login": "Вход, выдача JWT-токена",
    "me": "Данные текущего пользователя",
    "list_categories": "Список категорий",
    "create_category": "Создать категорию",
    "update_category": "Переименовать категорию",
    "delete_category": "Удалить категорию (если в ней нет тестов)",
    "list_tests": "Каталог тестов: поиск, фильтры, сортировка, пагинация",
    "get_test": "Данные одного теста",
    "create_test": "Создать тест",
    "update_test": "Изменить тест",
    "delete_test": "Удалить тест вместе с вопросами",
    "list_questions": "Вопросы теста с признаком правильности ответов",
    "add_question": "Добавить вопрос с вариантами ответов",
    "delete_question": "Удалить вопрос",
    "get_cart": "Корзина пользователя с суммами",
    "add_item": "Добавить тест в корзину",
    "set_quantity": "Изменить количество попыток в корзине",
    "remove_item": "Убрать тест из корзины",
    "checkout": "Оформить заказ из корзины, начислить попытки",
    "my_orders": "История заказов пользователя",
    "all_orders": "Все заказы",
    "get_order": "Один заказ (владелец или администратор)",
    "start_attempt": "Начать попытку прохождения, списать попытку",
    "submit_attempt": "Отправить ответы, получить результат и оценку",
    "my_tests": "Купленные тесты и остаток попыток",
    "my_attempts": "История попыток пользователя",
    "test_stats": "Статистика теста: средний результат, доля сдавших, процент верных по вопросам",
    "list_reviews": "Отзывы о тесте",
    "put_review": "Оставить или заменить свой отзыв и оценку",
    "delete_my_review": "Удалить свой отзыв",
    "delete_review": "Удалить любой отзыв (модерация)",
    "test_leaderboard": "Рейтинг лучших по тесту",
    "overall_leaderboard": "Общий рейтинг студентов",
}

FILES = {
    "main.py": "создание приложения, подключение роутеров, HTML-страницы, перевод ошибок",
    "database.py": "подключение к базе данных, сессия",
    "models.py": "ORM-модели SQLAlchemy",
    "schemas.py": "схемы Pydantic: проверка входных данных, формат ответов",
    "security.py": "хеширование паролей, JWT, проверка ролей",
    "grading.py": "проверка вопроса и перевод процента в оценку",
    "seed.py": "стартовые данные: пользователи, категории, тесты",
    "utils.py": "вспомогательная функция поиска объекта (404)",
    "i18n.py": "перевод сообщений API по заголовку Accept-Language",
    "auth.py": "регистрация, вход, текущий пользователь",
    "catalog.py": "категории, тесты, вопросы: просмотр и управление",
    "cart.py": "корзина",
    "orders.py": "оформление заказа, история заказов",
    "attempts.py": "прохождение теста, оценка, статистика",
    "reviews.py": "отзывы и оценки тестов",
    "leaderboard.py": "рейтинги",
    "base.html": "общий каркас страниц (меню, переключатель языка)",
    "catalog.html": "страница каталога с фильтрами",
    "test.html": "страница теста: описание, прохождение, отзывы",
    "cart.html": "страница корзины",
    "auth.html": "вход и регистрация",
    "profile.html": "личный кабинет",
    "leaderboard.html": "страница рейтинга",
    "app.js": "общие функции: запросы к API, перевод, меню",
    "dict.js": "словарь переводов интерфейса",
    "style.css": "оформление",
}


def e(text) -> str:
    return html.escape(str(text))


def table(headers, rows) -> str:
    head = "".join(f"<th>{e(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


# ---------- база данных ----------
def db_section() -> str:
    parts = ["<h2>Таблицы базы данных</h2>"]
    for t in Base.metadata.sorted_tables:
        rows = []
        for col in t.columns:
            notes = []
            if col.primary_key:
                notes.append("первичный ключ")
            for fk in col.foreign_keys:
                notes.append(f"внешний ключ → {fk.column.table.name}.{fk.column.name}")
            if col.unique:
                notes.append("уникальное")
            if not col.nullable and not col.primary_key:
                notes.append("обязательное")
            default = getattr(col.default, "arg", None)
            if default is not None and not callable(default):
                notes.append(f"по умолчанию {default!r}")
            rows.append((col.name, str(col.type), "; ".join(notes)))
        parts.append(f"<h3>Таблица {e(t.name)}</h3>" + table(["Столбец", "Тип", "Ограничения"], rows))
        pairs = [c for c in t.constraints if c.__class__.__name__ == "UniqueConstraint" and len(c.columns) > 1]
        for c in pairs:
            parts.append(f"<p>Уникальная пара столбцов: ({e(', '.join(col.name for col in c.columns))}).</p>")
    return "".join(parts)


def er_mermaid() -> str:
    kind = {"INTEGER": "int", "VARCHAR": "string", "BOOLEAN": "boolean", "DATETIME": "datetime", "FLOAT": "float", "JSON": "json"}
    lines = ["erDiagram"]
    for t in Base.metadata.sorted_tables:
        for col in t.columns:
            for fk in col.foreign_keys:
                lines.append(f'    {fk.column.table.name} ||--o{{ {t.name} : "{col.name}"')
    for t in Base.metadata.sorted_tables:
        lines.append(f"    {t.name} {{")
        for col in t.columns:
            base = str(col.type).split("(")[0]
            tag = " PK" if col.primary_key else (" FK" if col.foreign_keys else "")
            lines.append(f"        {kind.get(base, base.lower())} {col.name}{tag}")
        lines.append("    }")
    return "\n".join(lines) + "\n"


# ---------- API ----------
def dependency_calls(dependant) -> set:
    found = set()
    for d in dependant.dependencies:
        found.add(d.call)
        found |= dependency_calls(d)
    return found


def all_routes() -> list:
    """Маршруты из main.py и из всех файлов папки routers (так надёжнее, чем читать app.routes)."""
    found = [r for r in app.routes if isinstance(r, APIRoute)]
    for info in pkgutil.iter_modules(routers_pkg.__path__):
        module = importlib.import_module(f"app.routers.{info.name}")
        router = getattr(module, "router", None)
        if router is not None:
            found += [r for r in router.routes if isinstance(r, APIRoute)]
    return [r for r in found if r.include_in_schema]  # HTML-страницы в схему не входят


def api_section() -> str:
    rows = []
    for route in all_routes():
        calls = dependency_calls(route.dependant)
        who = "администратор" if require_admin in calls else "авторизованный" if get_current_user in calls else "все"
        for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
            rows.append((method, route.path, PURPOSE.get(route.endpoint.__name__, "—"), who, route.status_code or 200))
    order = {"GET": 0, "POST": 1, "PUT": 2, "DELETE": 3}
    rows.sort(key=lambda r: (r[1].split("/")[2] if r[1].count("/") > 1 else "", r[1], order.get(r[0], 9)))
    return f"<h2>Эндпоинты API ({len(rows)})</h2>" + table(["Метод", "Адрес", "Назначение", "Доступ", "Код успеха"], rows)


# ---------- схемы Pydantic ----------
def constraint_text(meta) -> str:
    name = type(meta).__name__
    if name == "Ge": return f"≥ {meta.ge}"
    if name == "Le": return f"≤ {meta.le}"
    if name == "Gt": return f"> {meta.gt}"
    if name == "Lt": return f"< {meta.lt}"
    if name == "MinLen": return f"длина ≥ {meta.min_length}"
    if name == "MaxLen": return f"длина ≤ {meta.max_length}"
    if getattr(meta, "pattern", None): return f"шаблон {meta.pattern}"
    return ""


def schema_section() -> str:
    rows = []
    for name, cls in inspect.getmembers(schemas, inspect.isclass):
        if not issubclass(cls, BaseModel) or cls.__module__ != schemas.__name__ or name == "ORM":
            continue
        fields = []
        for fname, f in cls.model_fields.items():
            ann = getattr(f.annotation, "__name__", None) or str(f.annotation).replace("typing.", "")
            rules = ", ".join(x for x in (constraint_text(m) for m in f.metadata) if x)
            fields.append(f"{fname}: {ann}" + (f" ({rules})" if rules else ""))
        rows.append((name, "; ".join(fields)))
    return "<h2>Схемы Pydantic</h2>" + table(["Схема", "Поля"], rows)


# ---------- структура проекта ----------
def structure_section() -> str:
    rows, total = [], 0
    for path in sorted(Path("app").rglob("*")):
        if path.is_dir() or "__pycache__" in path.parts or path.suffix not in {".py", ".html", ".js", ".css"} or path.name == "__init__.py":
            continue
        lines = len(path.read_text(encoding="utf-8").splitlines())
        total += lines
        rows.append((str(path).replace("\\", "/"), FILES.get(path.name, "—"), lines))
    rows.append(("Итого", f"{len(rows)} файлов", total))
    return "<h2>Структура проекта</h2>" + table(["Файл", "Назначение", "Строк"], rows)


CSS = ("body{font-family:'Times New Roman',serif;font-size:12pt} table{border-collapse:collapse;margin:8px 0 18px}"
       " td,th{border:1px solid #000;padding:3px 6px;vertical-align:top} th{background:#eee}")

if __name__ == "__main__":
    body = "".join([db_section(), api_section(), schema_section(), structure_section()])
    Path("docs_tables.html").write_text(
        f"<!doctype html><meta charset='utf-8'><title>Таблицы для записки</title><style>{CSS}</style>{body}", encoding="utf-8")
    Path("er_diagram.mmd").write_text(er_mermaid(), encoding="utf-8")
    print("Готово: docs_tables.html и er_diagram.mmd")
