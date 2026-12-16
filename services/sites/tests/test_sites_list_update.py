"""Pruebas de GET /sites y PATCH /sites/{siteId}/power (US-01)."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SITE_PAYLOAD = {
    "name": "Sitio Centro",
    "location": "Av. Principal 12",
    "maxPowerKw": 22.0,
}
SECOND_SITE = {
    "name": "Sitio Norte",
    "location": "Calle Universitaria 5",
    "maxPowerKw": 11.0,
}


def test_list_sites_is_empty_when_no_sites_exist(client: TestClient) -> None:
    """Sin sitios guardados, la respuesta es una lista vacía."""
    response = client.get("/sites")

    assert response.status_code == 200
    assert response.json() == []


def test_list_sites_returns_all_sites_with_contract_shape(client: TestClient) -> None:
    """El listado devuelve los sitios con los campos acordados."""
    client.post("/sites", json=SITE_PAYLOAD)
    client.post("/sites", json=SECOND_SITE)

    response = client.get("/sites")

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "name": "Sitio Centro", "location": "Av. Principal 12", "maxPowerKw": 22.0},
        {
            "id": 2,
            "name": "Sitio Norte",
            "location": "Calle Universitaria 5",
            "maxPowerKw": 11.0,
        },
    ]


def test_list_sites_does_not_modify_stored_data(
    client: TestClient, tmp_path: Path
) -> None:
    """Listar no altera la base de datos."""
    client.post("/sites", json=SITE_PAYLOAD)
    before = client.get("/sites").json()
    client.get("/sites")

    with sqlite3.connect(tmp_path / "sites.db") as connection:
        rows = connection.execute(
            "SELECT id, name, location, maxPowerKw FROM sites"
        ).fetchall()

    assert before == [
        {"id": 1, "name": "Sitio Centro", "location": "Av. Principal 12", "maxPowerKw": 22.0}
    ]
    assert rows == [(1, "Sitio Centro", "Av. Principal 12", 22.0)]


def test_update_power_returns_200_with_site(client: TestClient) -> None:
    """La respuesta contiene el sitio completo con la potencia nueva."""
    client.post("/sites", json=SITE_PAYLOAD)

    response = client.patch("/sites/1/power", json={"maxPowerKw": 30.0})

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "name": "Sitio Centro",
        "location": "Av. Principal 12",
        "maxPowerKw": 30.0,
    }


def test_update_power_persists_new_value(client: TestClient, tmp_path: Path) -> None:
    """El nuevo límite queda guardado en SQLite."""
    client.post("/sites", json=SITE_PAYLOAD)
    client.patch("/sites/1/power", json={"maxPowerKw": 30.0})

    with sqlite3.connect(tmp_path / "sites.db") as connection:
        value = connection.execute(
            "SELECT maxPowerKw FROM sites WHERE id = 1"
        ).fetchone()

    assert value == (30.0,)


def test_update_power_for_unknown_site_returns_404(client: TestClient) -> None:
    """Un sitio inexistente devuelve el sobre NOT_FOUND."""
    response = client.patch("/sites/999/power", json={"maxPowerKw": 30.0})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.parametrize("power", [0, -5])
def test_update_power_rejects_non_positive_values(
    client: TestClient, power: float
) -> None:
    """Potencia cero o negativa devuelve 400 con el sobre acordado."""
    client.post("/sites", json=SITE_PAYLOAD)

    response = client.patch("/sites/1/power", json={"maxPowerKw": power})

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "maxPowerKw debe ser mayor que 0"
