from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from core.config.config_manager import ConfigManager


def build_engine(database_url: str | None = None):
    database_url = database_url or ConfigManager.get_database_url()
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )
    if not database_url.startswith("postgresql+psycopg://"):
        raise ValueError("DATABASE_URL must use a PostgreSQL connection string")

    return create_engine(
        database_url,
        poolclass=NullPool,
        pool_pre_ping=True,
    )


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
