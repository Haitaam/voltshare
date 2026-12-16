"""Pruebas básicas del servicio Charging."""

from fastapi.testclient import TestClient

from services.charging.src.main import create_app


def test_health_returns_ok(client: TestClient) -> None:
    """El endpoint /health responde con el estado del servicio."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"service": "charging", "status": "ok"}


def test_app_can_be_initialized() -> None:
    """La aplicación FastAPI se crea con su título."""
    assert create_app().title == "VoltShare Charging Service"
