import pytest
from sqlalchemy.pool import NullPool

from utils.database.session import build_engine


def test_build_engine_uses_postgresql_psycopg_driver() -> None:
    engine = build_engine("postgresql://user:password@localhost/database")

    assert engine.url.drivername == "postgresql+psycopg"
    assert isinstance(engine.pool, NullPool)
    engine.dispose()


def test_build_engine_rejects_non_postgresql_url() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL must use a PostgreSQL"):
        build_engine("sqlite:///:memory:")
