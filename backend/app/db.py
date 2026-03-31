from __future__ import annotations

import os
from contextlib import contextmanager

from sqlmodel import Session, SQLModel, create_engine

from app.settings import settings


def _sqlite_url() -> str:
    # Note: use forward slashes in sqlite URL on Windows
    db_path = settings.sqlite_path.replace("\\", "/")
    return f"sqlite:///{db_path}"


engine = create_engine(_sqlite_url(), echo=False, connect_args={"check_same_thread": False})


def init_db() -> None:
    os.makedirs(os.path.dirname(settings.sqlite_path), exist_ok=True)
    SQLModel.metadata.create_all(engine)


@contextmanager
def session_scope():
    with Session(engine) as session:
        yield session

