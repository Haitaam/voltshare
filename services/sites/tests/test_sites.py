"""Pruebas de POST /sites (US-01)."""

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

SITE_PAYLOAD = {
    "name": "Sitio Centro",
    "location": "Av. Principal 12",
    "maxPowerKw": 22.0,
}


def test_create_site_returns_201_and_contract_shape(client: TestClient) -> None:
    """La respuesta usa los campos y el código definidos en la API."""
    response = client.post("/sites", json=SITE_PAYLOAD)

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Sitio Centro",
        "location": "Av. Principal 12",
        "maxPowerKw": 22.0,
    }


def test_generated_ids_are_unique_and_increasing(client: TestClient) -> None:
    """SQLite genera un identificador distinto para cada sitio."""
    first = client.post("/sites", json=SITE_PAYLOAD).json()
    second_payload = {**SITE_PAYLOAD, "name": "Sitio Norte"}
    second = client.post("/sites", json=second_payload).json()

    assert first["id"] == 1
    assert second["id"] == 2


def test_zero_power_is_rejected(client: TestClient) -> None:
    """Una potencia igual a cero devuelve 400 con el sobre de error."""
    response = client.post("/sites", json={**SITE_PAYLOAD, "maxPowerKw": 0})

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "maxPowerKw debe ser mayor que 0"
    assert error["details"][0]["field"] == "maxPowerKw"


def test_negative_power_is_rejected(client: TestClient) -> None:
    """Una potencia negativa también se rechaza."""
    response = client.post("/sites", json={**SITE_PAYLOAD, "maxPowerKw": -5})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_missing_required_fields_are_rejected(client: TestClient) -> None:
    """Pydantic devuelve 422 cuando falta un campo obligatorio."""
    for field in ("name", "location", "maxPowerKw"):
        payload = dict(SITE_PAYLOAD)
        del payload[field]
        response = client.post("/sites", json=payload)
        assert response.status_code == 422


def test_site_is_persisted_in_sqlite(client: TestClient, tmp_path: Path) -> None:
    """El sitio queda guardado en la base de datos SQLite aislada."""
    response = client.post("/sites", json=SITE_PAYLOAD)
    site_id = response.json()["id"]

    with sqlite3.connect(tmp_path / "sites.db") as connection:
        row = connection.execute(
            "SELECT id, name, location, maxPowerKw FROM sites WHERE id = ?",
            (site_id,),
        ).fetchone()

    assert row == (1, "Sitio Centro", "Av. Principal 12", 22.0)
