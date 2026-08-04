"""
database.py
MediSense AI — Phase 5: Database Engine & Session Factory

Provides:
  - SQLAlchemy engine bound to DATABASE_URL
  - SessionLocal factory for request-scoped sessions
  - get_db() dependency for FastAPI injection
  - create_tables() to initialize schema on startup
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ─── Database URL ─────────────────────────────────────────────────────────────
# Docker:   postgresql://medisense_user:medisense_pass@db:5432/medisense_db
# Local:    sqlite:///./medisense_dev.db  (fallback for development)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./medisense_dev.db",
)

# ─── SQLAlchemy setup ─────────────────────────────────────────────────────────
# For SQLite we need check_same_thread=False; PostgreSQL ignores it.
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


# ─── Dependency ───────────────────────────────────────────────────────────────
def get_db():
    """FastAPI dependency that yields a DB session and ensures cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── Table creation ───────────────────────────────────────────────────────────
def create_tables():
    """Create all tables defined by ORM models (idempotent)."""
    from api import db_models  # noqa: F401 — register models with Base
    Base.metadata.create_all(bind=engine)
