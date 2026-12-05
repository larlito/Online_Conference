"""Фабрика FastAPI и жизненный цикл учебного приложения."""

import os
from collections.abc import AsyncIterator
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import UTC
from datetime import datetime

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from src.api.accounts import accounts
from src.api.accounts import sessions
from src.api.dependencies import service_for_session
from src.api.errors import conflict_handler
from src.api.errors import http_handler
from src.api.errors import integrity_handler
from src.api.errors import problem_handler
from src.api.errors import storage_handler
from src.api.errors import validation_handler
from src.api.meetings import guests
from src.api.meetings import meetings
from src.api.meetings import room
from src.storage.database import database_url
from src.storage.database import make_engine
from src.usecases.errors import Problem
from src.web.pages import DIRECTORY
from src.web.pages import pages


def system_clock() -> datetime:
    """Возвращает текущее время платформы."""
    return datetime.now(UTC)


def bootstrap_admin(app: FastAPI) -> None:
    """Регистрирует администратора при заданных учётных данных."""
    email = app.state.admin_email
    password = app.state.admin_password
    if email is None and password is None:
        return
    if not email or not password:
        raise RuntimeError("Задайте одновременно ADMIN_EMAIL и ADMIN_PASSWORD.")
    with app.state.sessions.begin() as session:
        service_for_session(session, app.state.clock).bootstrap(email, password)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Подготавливает стартовую запись и освобождает пул после остановки."""
    try:
        await run_in_threadpool(bootstrap_admin, app)
        yield
    finally:
        app.state.engine.dispose()


def create_app(
    url: str | None = None,
    clock: Callable[[], datetime] = system_clock,
    admin_email: str | None = None,
    admin_password: str | None = None,
) -> FastAPI:
    """Собирает API с отдельным движком и управляемыми зависимостями."""
    app = FastAPI(
        title="Online Conference",
        description="Учебная платформа управления встречами, допуском гостей и посещаемостью.",
        lifespan=lifespan,
    )
    engine = make_engine(url or database_url())
    app.state.engine = engine
    app.state.sessions = sessionmaker(engine)
    app.state.clock = clock
    app.state.admin_email = (
        admin_email if admin_email is not None else os.environ.get("ADMIN_EMAIL")
    )
    app.state.admin_password = (
        admin_password if admin_password is not None else os.environ.get("ADMIN_PASSWORD")
    )
    app.exception_handler(Problem)(problem_handler)
    app.exception_handler(RequestValidationError)(validation_handler)
    app.exception_handler(ValueError)(conflict_handler)
    app.exception_handler(IntegrityError)(integrity_handler)
    app.exception_handler(SQLAlchemyError)(storage_handler)
    app.exception_handler(HTTPException)(http_handler)
    for router in (sessions, accounts, meetings, guests, room):
        app.include_router(router)
    app.include_router(pages)
    app.mount("/static", StaticFiles(directory=DIRECTORY / "static"), name="static")
    return app
