from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.features.message_triage.schemas import Triage
from app.llm import LLM
from app.main import create_app
from tests.fakes import FakeLLM

API_ROOT = Path(__file__).resolve().parents[1]

FAKE_TRIAGE = Triage(
    intent="book_service",
    is_heat_case=False,
    suggested_reply="Happy to help. What day works best for your oil change?",
)


@pytest.fixture(scope="session")
def settings() -> Settings:
    base = get_settings()
    if base.test_database_url is None:
        pytest.fail("TEST_DATABASE_URL is not set. Copy .env.example to .env and run `pnpm db:up`.")
    return base.model_copy(update={"database_url": base.test_database_url, "app_env": "test"})


@pytest.fixture(scope="session")
def engine(settings: Settings) -> Iterator[Engine]:
    alembic_config = Config(str(API_ROOT / "alembic.ini"))
    alembic_config.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(alembic_config, "head")
    engine = create_engine(settings.database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> Iterator[sessionmaker[Session]]:
    """Every test runs inside one transaction that is rolled back, so commits in the app never persist."""
    connection = engine.connect()
    transaction = connection.begin()
    yield sessionmaker(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    transaction.rollback()
    connection.close()


@pytest.fixture
def llm() -> LLM:
    return FakeLLM(FAKE_TRIAGE)


@pytest.fixture
def app(settings: Settings, session_factory: sessionmaker[Session], llm: LLM) -> Flask:
    return create_app(settings, session_factory=session_factory, llm=llm)


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
