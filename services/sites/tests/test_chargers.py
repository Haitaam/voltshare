"""Pruebas de los endpoints de cargadores (US-02)."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SITE_PAYLOAD = {
    "name": "Sitio Centro",
    "location": "Av. Principal 12",
    "maxPowerKw": 22.0,
}
CHARGER_PAYLOAD = {"nominalPowerKw": 11.0}


def test_register_charger_returns_201_and_contract_shape(client: TestClient) -> None:
    """La respuesta contiene los campos y el código definidos en la API."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    response = client.post(f"/sites/{site_id}/chargers", json=CHARGER_PAYLOAD)

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "siteId": site_id,
        "nominalPowerKw": 11.0,
        "status": "disponible",
    }


def test_list_chargers_returns_registered_chargers(client: TestClient) -> None:
    """El listado devuelve los cargadores del sitio."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]
    client.post(f"/sites/{site_id}/chargers", json=CHARGER_PAYLOAD)
    client.post(f"/sites/{site_id}/chargers", json={"nominalPowerKw": 7.0})

    response = client.get(f"/sites/{site_id}/chargers")

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "siteId": site_id, "nominalPowerKw": 11.0, "status": "disponible"},
        {"id": 2, "siteId": site_id, "nominalPowerKw": 7.0, "status": "disponible"},
    ]


def test_list_chargers_is_empty_for_site_without_chargers(client: TestClient) -> None:
    """Un sitio sin cargadores devuelve una lista vacía."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    response = client.get(f"/sites/{site_id}/chargers")

    assert response.status_code == 200
    assert response.json() == []


def test_register_charger_for_unknown_site_returns_404(client: TestClient) -> None:
    """No se pueden registrar cargadores en un sitio inexistente."""
    response = client.post("/sites/999/chargers", json=CHARGER_PAYLOAD)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_list_chargers_for_unknown_site_returns_404(client: TestClient) -> None:
    """Tampoco se pueden listar cargadores de un sitio inexistente."""
    response = client.get("/sites/999/chargers")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_missing_required_field_returns_422(client: TestClient) -> None:
    """Pydantic rechaza un cuerpo sin nominalPowerKw."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    response = client.post(f"/sites/{site_id}/chargers", json={})

    assert response.status_code == 422


@pytest.mark.parametrize("power", [0, -5])
def test_non_positive_power_is_rejected(client: TestClient, power: float) -> None:
    """Una potencia nominal no positiva devuelve 400 con el sobre acordado."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    response = client.post(
        f"/sites/{site_id}/chargers", json={"nominalPowerKw": power}
    )

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "nominalPowerKw debe ser mayor que 0"
    assert error["details"][0]["field"] == "nominalPowerKw"


def test_charger_is_persisted_with_site_relation(
    client: TestClient, tmp_path: Path
) -> None:
    """El cargador queda guardado en SQLite con su siteId."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]
    client.post(f"/sites/{site_id}/chargers", json=CHARGER_PAYLOAD)

    with sqlite3.connect(tmp_path / "sites.db") as connection:
        row = connection.execute(
            "SELECT id, siteId, nominalPowerKw, status FROM chargers"
        ).fetchone()

    assert row == (1, site_id, 11.0, "disponible")


def test_equal_power_chargers_are_distinct(client: TestClient) -> None:
    """El contrato no define un identificador único de cliente: no hay duplicado."""
    site_id = client.post("/sites", json=SITE_PAYLOAD).json()["id"]

    first = client.post(f"/sites/{site_id}/chargers", json=CHARGER_PAYLOAD).json()
    second = client.post(f"/sites/{site_id}/chargers", json=CHARGER_PAYLOAD).json()

    assert first["id"] != second["id"]
    assert first["nominalPowerKw"] == second["nominalPowerKw"] == 11.0
