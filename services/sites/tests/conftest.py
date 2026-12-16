"""Fixtures compartidas de las pruebas del servicio Sites."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.sites.src.config import Settings
from services.sites.src.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """Crea una app con una base de datos SQLite aislada por test."""
    settings = Settings(
        host="127.0.0.1",
        port=8001,
        database_path=str(tmp_path / "sites.db"),
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client
