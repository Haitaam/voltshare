"""Pruebas de POST /vehicles y GET /vehicles (US-03)."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

VEHICLE_PAYLOAD = {
    "plate": "1234-ABC",
    "model": "Renault Zoe",
    "batteryCapacityKwh": 52.0,
    "driverId": "driver-1",
}


def test_register_vehicle_returns_201_and_contract_shape(client: TestClient) -> None:
    """La respuesta contiene los campos y el código definidos en la API."""
    response = client.post("/vehicles", json=VEHICLE_PAYLOAD)

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "plate": "1234-ABC",
        "model": "Renault Zoe",
        "batteryCapacityKwh": 52.0,
        "driverId": "driver-1",
    }


def test_generated_ids_are_unique_and_increasing(client: TestClient) -> None:
    """SQLite genera un identificador distinto para cada vehículo."""
    first = client.post("/vehicles", json=VEHICLE_PAYLOAD).json()
    second_payload = {**VEHICLE_PAYLOAD, "plate": "5678-XYZ"}
    second = client.post("/vehicles", json=second_payload).json()

    assert first["id"] == 1
    assert second["id"] == 2


def test_list_vehicles_returns_all_registered(client: TestClient) -> None:
    """El listado devuelve los vehículos con la forma acordada."""
    client.post("/vehicles", json=VEHICLE_PAYLOAD)
    client.post(
        "/vehicles",
        json={**VEHICLE_PAYLOAD, "plate": "5678-XYZ", "model": "Nissan Leaf"},
    )

    response = client.get("/vehicles")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": 1,
            "plate": "1234-ABC",
            "model": "Renault Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": "driver-1",
        },
        {
            "id": 2,
            "plate": "5678-XYZ",
            "model": "Nissan Leaf",
            "batteryCapacityKwh": 52.0,
            "driverId": "driver-1",
        },
    ]


def test_list_vehicles_is_empty_when_no_vehicles_exist(client: TestClient) -> None:
    """Sin vehículos guardados, la respuesta es una lista vacía."""
    response = client.get("/vehicles")

    assert response.status_code == 200
    assert response.json() == []


def test_list_vehicles_can_be_filtered_by_driver(client: TestClient) -> None:
    """El filtro opcional driverId devuelve solo los vehículos del conductor."""
    client.post("/vehicles", json=VEHICLE_PAYLOAD)
    client.post(
        "/vehicles",
        json={**VEHICLE_PAYLOAD, "plate": "5678-XYZ", "driverId": "driver-2"},
    )

    response = client.get("/vehicles", params={"driverId": "driver-2"})

    assert response.status_code == 200
    assert [vehicle["plate"] for vehicle in response.json()] == ["5678-XYZ"]


@pytest.mark.parametrize("field", ["plate", "model", "batteryCapacityKwh", "driverId"])
def test_missing_required_fields_are_rejected(client: TestClient, field: str) -> None:
    """Pydantic devuelve 422 si falta un campo obligatorio."""
    payload = dict(VEHICLE_PAYLOAD)
    del payload[field]

    response = client.post("/vehicles", json=payload)

    assert response.status_code == 422


def test_invalid_field_type_is_rejected(client: TestClient) -> None:
    """Un tipo de dato incorrecto también produce 422."""
    payload = {**VEHICLE_PAYLOAD, "batteryCapacityKwh": "no-es-un-numero"}

    response = client.post("/vehicles", json=payload)

    assert response.status_code == 422


def test_duplicated_plate_returns_409(client: TestClient) -> None:
    """Una matrícula repetida devuelve el sobre CONFLICT."""
    client.post("/vehicles", json=VEHICLE_PAYLOAD)

    response = client.post("/vehicles", json=VEHICLE_PAYLOAD)

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "CONFLICT"
    assert error["details"][0]["field"] == "plate"


def test_vehicle_is_persisted_in_sqlite(client: TestClient, tmp_path: Path) -> None:
    """El vehículo queda guardado en la base de datos SQLite aislada."""
    vehicle_id = client.post("/vehicles", json=VEHICLE_PAYLOAD).json()["id"]

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        row = connection.execute(
            """
            SELECT id, plate, model, batteryCapacityKwh, driverId
            FROM vehicles WHERE id = ?
            """,
            (vehicle_id,),
        ).fetchone()

    assert row == (1, "1234-ABC", "Renault Zoe", 52.0, "driver-1")
