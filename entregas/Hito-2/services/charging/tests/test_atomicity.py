"""Pruebas de la transacción única de regeneración de horarios."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.charging.src import sites_client

VEHICLE = {
    "plate": "1234-ABC",
    "model": "Renault Zoe",
    "batteryCapacityKwh": 52.0,
    "driverId": "driver-1",
}


@pytest.fixture
def sites_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """Simula dos sitios de 22 kW con un cargador de 11 kW cada uno."""
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")

    def fake_site(_base_url: str, site_id: int) -> tuple[str, dict[str, object]]:
        return "exists", {
            "id": site_id,
            "name": f"Sitio {site_id}",
            "location": "Av. Principal 12",
            "maxPowerKw": 22.0,
        }

    def fake_chargers(
        _base_url: str, site_id: int
    ) -> tuple[str, list[dict[str, object]]]:
        return "exists", [
            {
                "id": 10 + site_id,
                "siteId": site_id,
                "nominalPowerKw": 11.0,
                "status": "disponible",
            }
        ]

    monkeypatch.setattr(sites_client, "fetch_site", fake_site)
    monkeypatch.setattr(sites_client, "fetch_chargers", fake_chargers)


def register_vehicle(client: TestClient, plate: str = "1234-ABC") -> None:
    client.post("/vehicles", json={**VEHICLE, "plate": plate})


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


def statuses(tmp_path: Path) -> list[tuple[int, str]]:
    with sqlite3.connect(tmp_path / "charging.db") as connection:
        return list(
            connection.execute("SELECT id, status FROM charging_requests ORDER BY id")
        )


def test_normal_generation_saves_assignments_unassigned_and_statuses(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Un horario normal guarda asignaciones, rechazos y estados coherentes."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T09:00:00")

    response = client.post("/schedules/generate", json={"siteId": 1})

    assert response.status_code == 200
    body = response.json()
    assert len(body["assignments"]) == 1
    assert len(body["unassigned"]) == 1
    with sqlite3.connect(tmp_path / "charging.db") as connection:
        assignments = connection.execute(
            "SELECT requestId FROM schedule_assignments"
        ).fetchall()
        unassigned = connection.execute(
            "SELECT requestId FROM schedule_unassigned"
        ).fetchall()
    assert len(assignments) == 1
    assert len(unassigned) == 1
    assert statuses(tmp_path) == [(1, "programada"), (2, "rechazada")]


def test_regeneration_has_no_duplicates(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Regenerar dos veces conserva un solo resultado por solicitud."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")

    first = client.post("/schedules/generate", json={"siteId": 1}).json()
    second = client.post("/schedules/generate", json={"siteId": 1}).json()

    assert first == second
    with sqlite3.connect(tmp_path / "charging.db") as connection:
        rows = connection.execute(
            "SELECT requestId FROM schedule_assignments"
        ).fetchall()
    assert rows == [(1,)]


def test_failed_insert_rolls_back_schedule_and_statuses(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Un fallo real de SQLite durante la inserción conserva el horario previo."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 1, "2026-12-01T09:00:00")
    client.post("/schedules/generate", json={"siteId": 1})

    before = client.get("/schedules/1").json()
    before_statuses = statuses(tmp_path)

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        connection.execute(
            """
            CREATE TRIGGER fail_second_unassigned
            BEFORE INSERT ON schedule_unassigned
            WHEN NEW.requestId = 2
            BEGIN
                SELECT RAISE(ABORT, 'fallo forzado en la transaccion');
            END
            """
        )

    with pytest.raises(sqlite3.IntegrityError):
        client.post("/schedules/generate", json={"siteId": 1})

    assert client.get("/schedules/1").json() == before
    assert statuses(tmp_path) == before_statuses


def test_regenerating_one_site_leaves_other_site_schedule_intact(
    client: TestClient, tmp_path: Path, sites_ok: None
) -> None:
    """Regenerar el sitio 1 no modifica el horario guardado del sitio 2."""
    register_vehicle(client)
    add_request(client, 1, "2026-12-01T09:00:00")
    add_request(client, 2, "2026-12-01T09:00:00")

    client.post("/schedules/generate", json={"siteId": 1})
    client.post("/schedules/generate", json={"siteId": 2})
    before_site_2 = client.get("/schedules/2").json()

    client.post("/schedules/generate", json={"siteId": 1})

    assert client.get("/schedules/2").json() == before_site_2
    with sqlite3.connect(tmp_path / "charging.db") as connection:
        site_2_assignments = connection.execute(
            """
            SELECT a.requestId FROM schedule_assignments AS a
            JOIN charging_requests AS r ON r.id = a.requestId
            WHERE r.siteId = 2
            """
        ).fetchall()
    assert site_2_assignments == [(2,)]
