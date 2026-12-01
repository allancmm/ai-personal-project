"""Import every feature's SQLAlchemy models here so Alembic autogenerate sees their tables."""

from app.features.message_triage.models import TriagedMessageRecord

__all__ = ["TriagedMessageRecord"]
