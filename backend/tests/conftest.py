"""Each test gets an empty database: SQLite by default, PostgreSQL if TEST_DATABASE_URL is set."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app import db
from app.main import app


@pytest.fixture
def session_factory(tmp_path):
    url = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    engine = db.make_engine(url)
    db.Base.metadata.drop_all(engine)
    db.Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    db.Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(session_factory):
    def override():
        with session_factory() as session:
            yield session

    app.dependency_overrides[db.get_session] = override
    # No "with" block: the lifespan would create tables on the real database.
    yield TestClient(app)
    app.dependency_overrides.clear()
