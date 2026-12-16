"""Pruebas de US-08: resumen de uso del sitio."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.charging.src import sites_client


@pytest.fixture
def sites_ok(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Simula sitios de 22 kW con dos cargadores de 11 kW por sitio."""
    site: dict[str, object] = {
        "id": 1,
        "name": "Sitio Centro",
        "location": "Av. Principal 12",
        "maxPowerKw": 22.0,
    }
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")
    monkeypatch.setattr(sites_client, "fetch_site", lambda *_: ("exists", dict(site)))

    def fake_chargers(
        _base_url: str, site_id: int
    ) -> tuple[str, list[dict[str, object]]]:
        return "exists", [
            {
                "id": 10 + site_id,
                "siteId": site_id,
                "nominalPowerKw": 11.0,
                "status": "disponible",
            },
            {
                "id": 20 + site_id,
                "siteId": site_id,
                "nominalPowerKw": 11.0,
                "status": "disponible",
            },
        ]

    monkeypatch.setattr(sites_client, "fetch_chargers", fake_chargers)
    return site


def register_vehicle(client: TestClient, plate: str = "1234-ABC") -> None:
    response = client.post(
        "/vehicles",
        json={
            "plate": plate,
            "model": "Renault Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": "driver-1",
        },
    )
    assert response.status_code == 201


def add_request(client: TestClient, site_id: int, start: str) -> int:
    response = client.post(
        "/requests",
        json={
            "vehicleId": 1,
            "siteId": site_id,
            "startTime": start,
            "durationMin": 60,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_summary_with_data(client: TestClient, sites_ok: dict[str, object]) -> None:
    """El resumen muestra franjas y cargadores ocupados del sitio."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    assert client.post("/schedules/generate", json={"siteId": 1}).status_code == 200

    response = client.get("/summaries/1")

    assert response.status_code == 200
    assert response.json() == {
        "siteId": 1,
        "slots": [
            {
                "startTime": "2026-12-01T09:00:00",
                "usedPowerKw": 11.0,
                "freePowerKw": 11.0,
            },
            {
                "startTime": "2026-12-01T10:00:00",
                "usedPowerKw": 0.0,
                "freePowerKw": 22.0,
            },
        ],
        "busyChargers": [11],
    }


def test_summary_without_requests_or_sessions(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """Un sitio sin solicitudes devuelve franjas y cargadores vacíos."""
    response = client.get("/summaries/1")

    assert response.status_code == 200
    assert response.json() == {"siteId": 1, "slots": [], "busyChargers": []}


def test_request_count_is_consistent_with_summary(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """Las solicitudes del sitio se reflejan en el número de franjas."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T10:00:00")
    client.post("/schedules/generate", json={"siteId": 1})

    requests = client.get("/requests", params={"siteId": 1}).json()
    summary = client.get("/summaries/1").json()

    assert len(requests) == 2
    # Dos sesiones consecutivas producen tres fronteras: 09:00, 10:00 y 11:00.
    assert len(summary["slots"]) == 3


def test_programmed_and_cancelled_sessions_are_distinguished(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """La cancelación reduce las sesiones activas y los cargadores ocupados."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T09:00:00")
    client.post("/schedules/generate", json={"siteId": 1})

    sessions_before = client.get("/sessions", params={"siteId": 1}).json()
    assert len(sessions_before) == 2
    assert client.delete(f"/sessions/{sessions_before[0]['id']}").status_code == 200

    sessions_after = client.get("/sessions", params={"siteId": 1}).json()
    statuses = sorted(item["status"] for item in sessions_after)
    summary = client.get("/summaries/1").json()

    assert statuses == ["cancelada", "programada"]
    assert len(summary["busyChargers"]) == 1
    # La sesión activa [09:00, 10:30) genera dos fronteras: inicio y fin.
    assert len(summary["slots"]) == 2


def test_used_and_free_power_calculation(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """La potencia libre es maxPowerKw menos la potencia usada."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    client.post("/schedules/generate", json={"siteId": 1})

    slot = client.get("/summaries/1").json()["slots"][0]

    assert slot["usedPowerKw"] + slot["freePowerKw"] == 22.0
    assert slot["usedPowerKw"] == 11.0


def test_cancelled_sessions_are_not_counted_as_active(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """Una sesión cancelada no consume potencia ni ocupa cargador."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    client.post("/schedules/generate", json={"siteId": 1})
    client.delete("/sessions/1")

    summary = client.get("/summaries/1").json()

    assert summary["slots"] == []
    assert summary["busyChargers"] == []


def test_summaries_are_isolated_between_sites(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """Cada resumen solo incluye los cargadores de su sitio."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 2, "2026-12-01T09:00:00")
    client.post("/schedules/generate", json={"siteId": 1})
    client.post("/schedules/generate", json={"siteId": 2})

    first = client.get("/summaries/1").json()
    second = client.get("/summaries/2").json()

    assert first["busyChargers"] == [11]
    assert second["busyChargers"] == [12]


def test_unknown_site_returns_404(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un sitio inexistente en Sites devuelve 404."""
    monkeypatch.setattr(sites_client, "fetch_site", lambda *_: ("missing", None))

    response = client.get("/summaries/999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_sites_unavailable_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si Sites no responde, se devuelve 503 SITES_UNAVAILABLE."""
    monkeypatch.setattr(sites_client, "fetch_site", lambda *_: ("unavailable", None))

    response = client.get("/summaries/1")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SITES_UNAVAILABLE"


def test_summary_matches_persisted_assignments(
    client: TestClient, tmp_path: Path, sites_ok: dict[str, object]
) -> None:
    """El resumen se recalcula desde lo guardado al generar y al cancelar."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    client.post("/schedules/generate", json={"siteId": 1})

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        row = connection.execute(
            "SELECT powerKw, chargerId FROM schedule_assignments WHERE requestId = 1"
        ).fetchone()
    summary = client.get("/summaries/1").json()

    assert summary["slots"][0]["usedPowerKw"] == row[0]
    assert summary["busyChargers"] == [row[1]]

    client.delete("/sessions/1")
    with sqlite3.connect(tmp_path / "charging.db") as connection:
        status = connection.execute(
            "SELECT status FROM schedule_assignments WHERE id = 1"
        ).fetchone()
    assert status == ("cancelada",)
    assert client.get("/summaries/1").json()["busyChargers"] == []


def test_partial_overlap_slots_include_start_and_end_boundaries(
    client: TestClient, sites_ok: dict[str, object]
) -> None:
    """Los cambios de ocupación aparecen al iniciar y al terminar sesiones."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T09:30:00")
    assert client.post("/schedules/generate", json={"siteId": 1}).status_code == 200

    response = client.get("/summaries/1")

    assert response.status_code == 200
    assert response.json() == {
        "siteId": 1,
        "slots": [
            {
                "startTime": "2026-12-01T09:00:00",
                "usedPowerKw": 11.0,
                "freePowerKw": 11.0,
            },
            {
                "startTime": "2026-12-01T09:30:00",
                "usedPowerKw": 22.0,
                "freePowerKw": 0.0,
            },
            {
                "startTime": "2026-12-01T10:00:00",
                "usedPowerKw": 11.0,
                "freePowerKw": 11.0,
            },
            {
                "startTime": "2026-12-01T10:30:00",
                "usedPowerKw": 0.0,
                "freePowerKw": 22.0,
            },
        ],
        "busyChargers": [11, 21],
    }

    # La sesión cancelada deja de aportar fronteras y potencia.
    assert client.delete("/sessions/1").status_code == 200
    after_cancel = client.get("/summaries/1").json()
    assert [slot["startTime"] for slot in after_cancel["slots"]] == [
        "2026-12-01T09:30:00",
        "2026-12-01T10:30:00",
    ]
    assert [slot["usedPowerKw"] for slot in after_cancel["slots"]] == [11.0, 0.0]
    assert [slot["freePowerKw"] for slot in after_cancel["slots"]] == [11.0, 22.0]
    assert after_cancel["busyChargers"] == [21]
