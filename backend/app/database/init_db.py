"""Database initialization helper."""

from __future__ import annotations

import logging

from sqlalchemy import text

from app.database.base import Base
from app.database.session import get_engine
from app.models import models  # noqa: F401  (ensures metadata registration)

logger = logging.getLogger(__name__)


def init_db() -> None:
    """Ensure tables exist and enable pgvector when on PostgreSQL if permitted."""
    engine = get_engine()
    if engine.dialect.name == "postgresql":
        try:
            with engine.begin() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        except Exception as exc:
            logger.info("pgvector extension not enabled (continuing without it): %s", exc)
    Base.metadata.create_all(bind=engine)
