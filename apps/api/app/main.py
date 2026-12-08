import json
import logging

import anthropic
from flask import Flask
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker
from werkzeug.exceptions import HTTPException

from app.config import Settings, get_settings
from app.db import SESSION_FACTORY_KEY, close_session, create_session_factory, get_session
from app.features.message_triage.routes import message_triage
from app.llm import LLM, LLM_KEY, AnthropicLLM, LLMOutputError, MissingApiKeyError

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    session_factory: sessionmaker[Session] | None = None,
    llm: LLM | None = None,
) -> Flask:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.extensions[SESSION_FACTORY_KEY] = session_factory or create_session_factory(settings.database_url)
    app.extensions[LLM_KEY] = llm or AnthropicLLM(settings.anthropic_api_key)
    app.teardown_appcontext(close_session)

    app.register_blueprint(message_triage)
    register_error_handlers(app)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        get_session().execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def invalid_request(error: ValidationError):
        return {"error": "invalid_request", "details": json.loads(error.json(include_url=False))}, 422

    @app.errorhandler(MissingApiKeyError)
    def llm_not_configured(error: MissingApiKeyError):
        return {"error": "llm_not_configured", "message": str(error)}, 503

    @app.errorhandler(anthropic.APIError)
    def llm_failed(error: anthropic.APIError):
        logger.exception("LLM call failed")
        return {"error": "llm_failed", "message": error.message}, 502

    @app.errorhandler(LLMOutputError)
    def llm_bad_output(error: LLMOutputError):
        logger.exception("LLM returned unusable output")
        return {"error": "llm_failed", "message": str(error)}, 502

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        return {"error": error.name, "message": error.description}, error.code or 500
