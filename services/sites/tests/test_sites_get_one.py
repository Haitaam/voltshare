"""Pruebas de GET /sites/{siteId} (US-01)."""

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

SITE_PAYLOAD = {
    "name": "Sitio Centro",
    "location": "Av. Principal 12",
    "maxPowerKw": 22.0,
}


def test_get_existing_site_returns_200(client: TestClient) -> None:
    """Un sitio existente se devuelve con HTTP 200."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    response = client.get(f"/sites/{site_id}")

    assert response.status_code == 200


def test_get_existing_site_returns_contract_fields(client: TestClient) -> None:
    """La respuesta contiene exactamente los campos acordados."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    response = client.get(f"/sites/{site_id}")

    assert response.json() == {
        "id": site_id,
        "name": "Sitio Centro",
        "location": "Av. Principal 12",
        "maxPowerKw": 22.0,
    }


def test_get_unknown_site_returns_404(client: TestClient) -> None:
    """Un identificador inexistente devuelve el sobre NOT_FOUND."""
    response = client.get("/sites/999")

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "NOT_FOUND"
    assert error["message"] == "Sitio 999 no encontrado"


def test_get_site_does_not_modify_stored_data(
    client: TestClient, tmp_path: Path
) -> None:
    """Consultar un sitio no altera la base de datos."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]
    before = client.get("/sites").json()

    client.get(f"/sites/{site_id}")

    with sqlite3.connect(tmp_path / "sites.db") as connection:
        rows = connection.execute(
            "SELECT id, name, location, maxPowerKw FROM sites"
        ).fetchall()

    assert client.get("/sites").json() == before
    assert rows == [(1, "Sitio Centro", "Av. Principal 12", 22.0)]
