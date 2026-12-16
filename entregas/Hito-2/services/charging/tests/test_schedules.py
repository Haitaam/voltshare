"""Pruebas de POST /schedules/generate y GET /schedules/{siteId} (US-05)."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.charging.src import sites_client

SITE = {"id": 1, "name": "Sitio Centro", "location": "Av. Principal 12", "maxPowerKw": 22.0}
CHARGERS = [
    {"id": 3, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible"},
    {"id": 4, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible"},
]


@pytest.fixture
def sites_schedule_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """Simula sitios válidos con dos cargadores disponibles por sitio."""
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")

    def fake_site(*_: object) -> tuple[str, dict[str, object]]:
        return "exists", dict(SITE)

    def fake_chargers(base_url: str, site_id: int) -> tuple[str, list[dict[str, object]]]:
        return "exists", [
            {**charger, "siteId": site_id} for charger in CHARGERS
        ]

    monkeypatch.setattr(sites_client, "fetch_site", fake_site)
    monkeypatch.setattr(sites_client, "fetch_chargers", fake_chargers)


def register_vehicle(client: TestClient, plate: str = "1234-ABC", driver: str = "driver-1") -> None:
    client.post(
        "/vehicles",
        json={
            "plate": plate,
            "model": "Renault Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": driver,
        },
    )


def request_session(
    client: TestClient, site_id: int, start: str, duration: int = 90
) -> int:
    response = client.post(
        "/requests",
        json={
            "vehicleId": 1,
            "siteId": site_id,
            "startTime": start,
            "durationMin": duration,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_generate_schedule_with_several_requests(
    client: TestClient, sites_schedule_ok: None
) -> None:
    """El horario contiene asignaciones para las solicitudes del sitio."""
    register_vehicle(client)
    request_session(client, 1, "2026-12-01T09:00:00")
    request_session(client, 1, "2026-12-01T10:00:00")

    response = client.post("/schedules/generate", json={"siteId": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["siteId"] == 1
    assert len(body["assignments"]) == 2
    assert all(item["status"] == "programada" for item in body["assignments"])
    assert body["assignments"][0]["endTime"] == "2026-12-01T10:30:00"


def test_assignments_follow_chronological_order(
    client: TestClient, sites_schedule_ok: None
) -> None:
    """Las solicitudes se ordenan por startTime de forma ascendente."""
    register_vehicle(client)
    first = request_session(client, 1, "2026-12-01T09:00:00")
    request_session(client, 1, "2026-12-01T10:00:00")
    request_session(client, 1, "2026-12-01T11:00:00")

    response = client.post("/schedules/generate", json={"siteId": 1}).json()

    assert response["assignments"][0]["requestId"] == first
    # El primer cargador se libera a las 10:30 y puede reutilizarse a las 11:00.
    assert [item["startTime"] for item in response["assignments"]] == [
        "2026-12-01T09:00:00",
        "2026-12-01T10:00:00",
        "2026-12-01T11:00:00",
    ]
    assert response["unassigned"] == []


def test_get_generated_schedule(client: TestClient, sites_schedule_ok: None) -> None:
    """GET devuelve exactamente el último horario generado."""
    register_vehicle(client)
    request_session(client, 1, "2026-12-01T09:00:00")
    generated = client.post("/schedules/generate", json={"siteId": 1}).json()

    response = client.get("/schedules/1")

    assert response.status_code == 200
    assert response.json() == generated


def test_site_without_requests_generates_empty_schedule(
    client: TestClient, sites_schedule_ok: None
) -> None:
    """Un sitio sin solicitudes produce un horario vacío."""
    response = client.post("/schedules/generate", json={"siteId": 1})

    assert response.status_code == 200
    assert response.json() == {"siteId": 1, "assignments": [], "unassigned": []}


def test_requests_from_other_sites_are_not_included(
    client: TestClient, sites_schedule_ok: None
) -> None:
    """Cada horario incluye solo las solicitudes de su sitio."""
    register_vehicle(client)
    site_one = request_session(client, 1, "2026-12-01T09:00:00")
    site_two = request_session(client, 2, "2026-12-01T09:30:00")

    first = client.post("/schedules/generate", json={"siteId": 1}).json()
    second = client.post("/schedules/generate", json={"siteId": 2}).json()

    assert [item["requestId"] for item in first["assignments"]] == [site_one]
    assert [item["requestId"] for item in second["assignments"]] == [site_two]


def test_regenerating_does_not_duplicate_assignments(
    client: TestClient, sites_schedule_ok: None
) -> None:
    """Generar dos veces no duplica asignaciones ni cambia el horario."""
    register_vehicle(client)
    request_session(client, 1, "2026-12-01T09:00:00")

    first = client.post("/schedules/generate", json={"siteId": 1}).json()
    second = client.post("/schedules/generate", json={"siteId": 1}).json()

    assert first == second
    assert [item["requestId"] for item in second["assignments"]] == [1]


def test_unknown_site_returns_404(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un sitio inexistente en Sites devuelve 404."""
    monkeypatch.setattr(sites_client, "fetch_site", lambda *_: ("missing", None))

    response = client.post("/schedules/generate", json={"siteId": 999})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_sites_unavailable_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si Sites no responde, se devuelve 503 SITES_UNAVAILABLE."""
    monkeypatch.setattr(sites_client, "fetch_site", lambda *_: ("unavailable", None))

    response = client.post("/schedules/generate", json={"siteId": 1})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SITES_UNAVAILABLE"


def test_assignments_are_persisted_in_sqlite(
    client: TestClient, tmp_path: Path, sites_schedule_ok: None
) -> None:
    """Las asignaciones y el estado de las solicitudes quedan guardados."""
    register_vehicle(client)
    request_id = request_session(client, 1, "2026-12-01T09:00:00")

    client.post("/schedules/generate", json={"siteId": 1})

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        row = connection.execute(
            """
            SELECT requestId, chargerId, powerKw, status
            FROM schedule_assignments WHERE requestId = ?
            """,
            (request_id,),
        ).fetchone()
        request_status = connection.execute(
            "SELECT status FROM charging_requests WHERE id = ?", (request_id,)
        ).fetchone()

    assert row == (request_id, 3, 11.0, "programada")
    assert request_status == ("programada",)


def test_get_schedule_without_generation_returns_404(client: TestClient) -> None:
    """Sin horario generado, el contrato indica 404."""
    response = client.get("/schedules/1")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
