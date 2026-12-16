"""Pruebas de US-07: ver y cancelar sesiones programadas."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.charging.src import sites_client


@pytest.fixture
def sites_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """Simula un sitio de 22 kW con dos cargadores de 11 kW."""
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")
    monkeypatch.setattr(
        sites_client,
        "fetch_site",
        lambda *_: (
            "exists",
            {"id": 1, "name": "Sitio Centro", "location": "Av. 12", "maxPowerKw": 22.0},
        ),
    )
    monkeypatch.setattr(
        sites_client,
        "fetch_chargers",
        lambda *_: (
            "exists",
            [
                {"id": 3, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible"},
                {"id": 4, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible"},
            ],
        ),
    )


def register_vehicle(client: TestClient, vehicle_id: int, driver: str) -> None:
    response = client.post(
        "/vehicles",
        json={
            "plate": f"123{vehicle_id}-ABC",
            "model": "Renault Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": driver,
        },
    )
    assert response.status_code == 201


def add_request(client: TestClient, vehicle_id: int, start: str) -> None:
    response = client.post(
        "/requests",
        json={
            "vehicleId": vehicle_id,
            "siteId": 1,
            "startTime": start,
            "durationMin": 90,
        },
    )
    assert response.status_code == 201


def prepare_sessions(client: TestClient) -> None:
    register_vehicle(client, 1, "driver-1")
    register_vehicle(client, 2, "driver-2")
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 2, "2026-12-01T10:00:00")
    response = client.post("/schedules/generate", json={"siteId": 1})
    assert response.status_code == 200


def test_list_sessions_returns_fields(client: TestClient, sites_ok: None) -> None:
    """El listado incluye sitio, cargador, franja horaria y estado."""
    prepare_sessions(client)

    response = client.get("/sessions")

    assert response.status_code == 200
    sessions = response.json()
    assert len(sessions) == 2
    assert sessions[0] == {
        "id": 1,
        "requestId": 1,
        "siteId": 1,
        "chargerId": 3,
        "startTime": "2026-12-01T09:00:00",
        "endTime": "2026-12-01T10:30:00",
        "status": "programada",
    }


def test_sessions_can_be_filtered_by_driver(client: TestClient, sites_ok: None) -> None:
    """Un conductor solo ve sus propias sesiones."""
    prepare_sessions(client)

    response = client.get("/sessions", params={"driverId": "driver-2"})

    assert response.status_code == 200
    assert [item["requestId"] for item in response.json()] == [2]


def test_sessions_can_be_filtered_by_site(client: TestClient, sites_ok: None) -> None:
    """El filtro siteId devuelve una lista vacía si no hay sesiones del sitio."""
    prepare_sessions(client)

    response = client.get("/sessions", params={"siteId": 999})

    assert response.status_code == 200
    assert response.json() == []


def test_empty_sessions_before_generation(client: TestClient) -> None:
    """Sin horario generado, no hay sesiones."""
    response = client.get("/sessions")

    assert response.status_code == 200
    assert response.json() == []


def test_unknown_session_returns_404(client: TestClient) -> None:
    """Cancelar una sesión inexistente devuelve 404."""
    response = client.delete("/sessions/999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_cancel_programmed_session_and_persist(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Cancelar cambia el estado de la sesión y de su solicitud en SQLite."""
    prepare_sessions(client)

    response = client.delete("/sessions/1")

    assert response.status_code == 200
    assert response.json() == {"id": 1, "status": "cancelada"}

    sessions = client.get("/sessions", params={"driverId": "driver-1"}).json()
    assert sessions[0]["status"] == "cancelada"

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        session_status = connection.execute(
            "SELECT status FROM schedule_assignments WHERE id = 1"
        ).fetchone()
        request_status = connection.execute(
            "SELECT status FROM charging_requests WHERE id = 1"
        ).fetchone()
    assert session_status == ("cancelada",)
    assert request_status == ("cancelada",)


def test_cancel_twice_returns_409(client: TestClient, sites_ok: None) -> None:
    """Una sesión ya cancelada no puede cancelarse de nuevo."""
    prepare_sessions(client)
    client.delete("/sessions/1")

    response = client.delete("/sessions/1")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


def test_cancelling_one_driver_does_not_affect_another(
    client: TestClient, sites_ok: None
) -> None:
    """La cancelación no modifica las sesiones de otros conductores."""
    prepare_sessions(client)

    client.delete("/sessions/1")

    other = client.get("/sessions", params={"driverId": "driver-2"}).json()
    assert len(other) == 1
    assert other[0]["status"] == "programada"


def test_cancelled_session_frees_capacity_on_regeneration(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Tras cancelar, la potencia liberada permite programar otra solicitud."""
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")
    monkeypatch.setattr(
        sites_client,
        "fetch_site",
        lambda *_: (
            "exists",
            {"id": 1, "name": "Sitio", "location": "Av", "maxPowerKw": 22.0},
        ),
    )
    monkeypatch.setattr(
        sites_client,
        "fetch_chargers",
        lambda *_: (
            "exists",
            [{"id": 3, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible"}],
        ),
    )
    register_vehicle(client, 1, "driver-1")
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T09:00:00")

    first = client.post("/schedules/generate", json={"siteId": 1}).json()
    assert len(first["assignments"]) == 1
    assert len(first["unassigned"]) == 1

    client.delete("/sessions/1")
    regenerated = client.post("/schedules/generate", json={"siteId": 1}).json()

    assert [item["requestId"] for item in regenerated["assignments"]] == [2]
    assert regenerated["unassigned"] == []


def test_cancelled_session_survives_regeneration(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Tras regenerar, la sesión cancelada sigue visible una sola vez."""
    register_vehicle(client, 1, "driver-1")
    add_request(client, 1, "2026-12-01T09:00:00")

    assert client.post("/schedules/generate", json={"siteId": 1}).status_code == 200
    cancelled_response = client.delete("/sessions/1")
    assert cancelled_response.status_code == 200

    regeneration = client.post("/schedules/generate", json={"siteId": 1})
    assert regeneration.status_code == 200

    sessions = client.get("/sessions").json()
    cancelled = [item for item in sessions if item["requestId"] == 1]
    assert len(cancelled) == 1
    assert cancelled[0]["status"] == "cancelada"

    requests = client.get("/requests").json()
    assert requests[0]["status"] == "cancelada"

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        request_status = connection.execute(
            "SELECT status FROM charging_requests WHERE id = 1"
        ).fetchone()
        session_rows = connection.execute(
            "SELECT id, status FROM schedule_assignments WHERE requestId = 1"
        ).fetchall()
    assert request_status == ("cancelada",)
    assert len(session_rows) == 1
    assert session_rows[0][1] == "cancelada"


def test_regeneration_does_not_reactivate_cancelled_session(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Dos regeneraciones no reactivan ni duplican la sesión cancelada."""
    register_vehicle(client, 1, "driver-1")
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T09:00:00")

    assert client.post("/schedules/generate", json={"siteId": 1}).status_code == 200
    assert client.delete("/sessions/1").status_code == 200

    assert client.post("/schedules/generate", json={"siteId": 1}).status_code == 200
    assert client.post("/schedules/generate", json={"siteId": 1}).status_code == 200

    sessions = client.get("/sessions").json()
    cancelled = [item for item in sessions if item["requestId"] == 1]
    assert len(cancelled) == 1
    assert cancelled[0]["status"] == "cancelada"
    assert not any(
        item["requestId"] == 1 and item["status"] == "programada"
        for item in sessions
    )

    requests = client.get("/requests").json()
    assert requests[0]["status"] == "cancelada"

    schedule = client.get("/schedules/1").json()
    assert 1 not in [item["requestId"] for item in schedule["assignments"]]

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        rows = connection.execute(
            "SELECT id, status FROM schedule_assignments WHERE requestId = 1"
        ).fetchall()
        request_status = connection.execute(
            "SELECT status FROM charging_requests WHERE id = 1"
        ).fetchone()
    assert len(rows) == 1
    assert rows[0][1] == "cancelada"
    assert request_status == ("cancelada",)
