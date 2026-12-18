import os

os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-000")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://bagnote:bagnote@localhost:5432/bagnote",
)

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings

get_settings.cache_clear()


class FakeEngine:
    async def dispose(self) -> None:
        return None


class FakeHttpClient:
    async def aclose(self) -> None:
        return None


@pytest.fixture
def client(monkeypatch):
    def create_engine(settings):
        return FakeEngine()

    def create_session_factory(engine):
        return object()

    def create_http_client(settings):
        return FakeHttpClient()

    monkeypatch.setattr("app.main.create_engine", create_engine)
    monkeypatch.setattr("app.main.create_session_factory", create_session_factory)
    monkeypatch.setattr("app.main.create_http_client", create_http_client)

    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client
