"""Миграции используют тот же URL, что и приложение."""

from alembic import context
from sqlalchemy import Connection

from src.storage.database import database_url
from src.storage.database import make_engine
from src.storage.models import Base


def run_online(connection: Connection, *, render_as_batch: bool = False) -> None:
    """Применяет ревизии и задаёт способ генерации команд для активного диалекта."""
    context.configure(
        connection=connection, target_metadata=Base.metadata, render_as_batch=render_as_batch
    )
    with context.begin_transaction():
        context.run_migrations()


def run_sqlite(connection: Connection) -> None:
    """Выполняет перестройку таблиц атомарно и проверяет связи до фиксации."""
    connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
    connection.commit()
    try:
        with connection.begin():
            connection.exec_driver_sql("BEGIN")
            run_online(connection, render_as_batch=True)
            if connection.exec_driver_sql("PRAGMA foreign_key_check").first() is not None:
                raise RuntimeError("Миграция SQLite нарушила ограничения внешних ключей.")
    finally:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()


def run_migrations() -> None:
    """Применяет ревизии онлайн или выводит соответствующий SQL."""
    if context.is_offline_mode():
        context.configure(url=database_url(), target_metadata=Base.metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = make_engine(database_url())
    try:
        with engine.connect() as connection:
            if connection.dialect.name == "sqlite":
                run_sqlite(connection)
            else:
                run_online(connection)
    finally:
        engine.dispose()


run_migrations()
