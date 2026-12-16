"""Pruebas de POST /requests y GET /requests (US-04)."""

import sqlite3
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from services.charging.src import sites_client

VEHICLE_PAYLOAD = {
    "plate": "1234-ABC",
    "model": "Renault Zoe",
    "batteryCapacityKwh": 52.0,
    "driverId": "driver-1",
}
REQUEST_PAYLOAD = {
    "vehicleId": 1,
    "siteId": 1,
    "startTime": "2026-12-01T09:00:00",
    "durationMin": 90,
}


@pytest.fixture
def sites_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """Simula que Sites Service responde correctamente."""
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")


def register_vehicle(client: TestClient, **changes: object) -> dict[str, object]:
    """Crea un vehículo para usar como referencia en las solicitudes."""
    payload = {**VEHICLE_PAYLOAD, **changes}
    return client.post("/vehicles", json=payload).json()


def test_create_request_returns_201_and_contract_shape(
    client: TestClient, sites_ok: None
) -> None:
    """La respuesta usa los campos y el estado definidos en la API."""
    register_vehicle(client)

    response = client.post("/requests", json=REQUEST_PAYLOAD)

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "vehicleId": 1,
        "siteId": 1,
        "startTime": "2026-12-01T09:00:00",
        "durationMin": 90,
        "status": "pendiente",
    }


def test_unknown_vehicle_returns_400(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un vehículo inexistente se rechaza sin consultar Sites Service."""

    def fail_if_called(*_: object) -> str:
        raise AssertionError("No se debe consultar Sites si el vehículo no existe")

    monkeypatch.setattr(sites_client, "check_site", fail_if_called)

    response = client.post("/requests", json=REQUEST_PAYLOAD)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unknown_site_returns_404(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un sitio inexistente en Sites produce 404."""
    register_vehicle(client)
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "missing")

    response = client.post("/requests", json=REQUEST_PAYLOAD)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_sites_unavailable_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si Sites no responde, se devuelve 503 SITES_UNAVAILABLE."""
    register_vehicle(client)
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "unavailable")

    response = client.post("/requests", json=REQUEST_PAYLOAD)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SITES_UNAVAILABLE"


def test_timeout_returns_503(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un timeout al consultar Sites también produce 503."""
    register_vehicle(client)

    def raise_timeout(*_: object) -> str:
        raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(sites_client, "check_site", raise_timeout)

    response = client.post("/requests", json=REQUEST_PAYLOAD)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SITES_UNAVAILABLE"


@pytest.mark.parametrize("field", ["vehicleId", "siteId", "startTime", "durationMin"])
def test_missing_required_fields_are_rejected(client: TestClient, field: str) -> None:
    """Pydantic devuelve 422 si falta un campo obligatorio."""
    payload = dict(REQUEST_PAYLOAD)
    del payload[field]

    response = client.post("/requests", json=payload)

    assert response.status_code == 422


def test_invalid_field_type_is_rejected(client: TestClient) -> None:
    """Un tipo incorrecto en durationMin produce 422."""
    payload = {**REQUEST_PAYLOAD, "durationMin": "noventa"}

    response = client.post("/requests", json=payload)

    assert response.status_code == 422


def test_request_is_persisted_in_sqlite(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """La solicitud queda guardada en la base de datos de Charging."""
    register_vehicle(client)
    request_id = client.post("/requests", json=REQUEST_PAYLOAD).json()["id"]

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        row = connection.execute(
            """
            SELECT id, vehicleId, siteId, startTime, durationMin, status
            FROM charging_requests WHERE id = ?
            """,
            (request_id,),
        ).fetchone()

    assert row == (1, 1, 1, "2026-12-01T09:00:00", 90, "pendiente")


def test_failed_site_validation_does_not_save_request(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si falla la validación del sitio, no se guarda ninguna solicitud."""
    register_vehicle(client)
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "missing")

    client.post("/requests", json=REQUEST_PAYLOAD)

    assert client.get("/requests").json() == []


def test_list_requests_returns_all(client: TestClient, sites_ok: None) -> None:
    """El listado devuelve todas las solicitudes registradas."""
    register_vehicle(client)
    client.post("/requests", json=REQUEST_PAYLOAD)
    client.post(
        "/requests", json={**REQUEST_PAYLOAD, "siteId": 2, "durationMin": 60}
    )

    response = client.get("/requests")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [1, 2]


def test_list_requests_is_empty_when_no_requests_exist(client: TestClient) -> None:
    """Sin solicitudes guardadas, la respuesta es una lista vacía."""
    response = client.get("/requests")

    assert response.status_code == 200
    assert response.json() == []


def test_list_requests_filters_by_driver_and_site(
    client: TestClient, sites_ok: None
) -> None:
    """Los filtros opcionales driverId y siteId devuelven solo los resultados."""
    register_vehicle(client)
    register_vehicle(client, plate="5678-XYZ", driverId="driver-2")
    client.post("/requests", json=REQUEST_PAYLOAD)
    client.post(
        "/requests",
        json={"vehicleId": 2, "siteId": 2, "startTime": "2026-12-01T11:00:00", "durationMin": 60},
    )

    by_driver = client.get("/requests", params={"driverId": "driver-2"}).json()
    by_site = client.get("/requests", params={"siteId": 1}).json()

    assert [item["id"] for item in by_driver] == [2]
    assert [item["id"] for item in by_site] == [1]
