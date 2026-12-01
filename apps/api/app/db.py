from flask import current_app, g
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

SESSION_FACTORY_KEY = "db_session_factory"


class Base(DeclarativeBase):
    pass


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    engine = create_engine(database_url, pool_pre_ping=True)
    return sessionmaker(engine, expire_on_commit=False)


def get_session() -> Session:
    """One session per request, closed by `close_session` when the app context ends."""
    if "db_session" not in g:
        session_factory: sessionmaker[Session] = current_app.extensions[SESSION_FACTORY_KEY]
        g.db_session = session_factory()
    return g.db_session


def close_session(_error: BaseException | None = None) -> None:
    session: Session | None = g.pop("db_session", None)
    if session is not None:
        session.close()
