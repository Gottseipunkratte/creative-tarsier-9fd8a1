from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
_db_url = settings.resolved_database_url()
_connect_args = {"check_same_thread": False} if _db_url.startswith("sqlite") else {}
engine = create_engine(_db_url, connect_args=_connect_args, pool_pre_ping=not _db_url.startswith("sqlite"))


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:  # noqa: ANN001
    if not _db_url.startswith("sqlite"):
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


_default_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
SessionLocal = _default_session_factory
_session_factory = _default_session_factory


def configure_session_factory(factory: sessionmaker[Session] | None = None) -> None:
    """Erlaubt Tests, dieselbe Session-Factory wie get_db zu nutzen (Middleware/Scheduler)."""
    global SessionLocal, _session_factory
    if factory is None:
        _session_factory = _default_session_factory
        SessionLocal = _default_session_factory
    else:
        _session_factory = factory
        SessionLocal = factory


def get_session_factory() -> sessionmaker[Session]:
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    db = _session_factory()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "workspaces").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)


def database_backend() -> str:
    url = get_settings().resolved_database_url()
    if url.startswith("postgresql"):
        return "postgresql"
    if url.startswith("sqlite"):
        return "sqlite"
    return url.split(":", 1)[0]
