"""Pruebas de la restricción de potencia del scheduler (US-06)."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.charging.src import scheduler, sites_client
from services.charging.src.models import (
    AssignmentResponse,
    RequestResponse,
)


def request(item_id: int, start: str, duration: int) -> RequestResponse:
    return RequestResponse(
        id=item_id,
        vehicleId=1,
        siteId=1,
        startTime=start,
        durationMin=duration,
        status="pendiente",
    )


def charger(item_id: int, power: float, status: str = "disponible") -> dict[str, object]:
    return {
        "id": item_id,
        "siteId": 1,
        "nominalPowerKw": power,
        "status": status,
    }


def peak_of(assignments: list[AssignmentResponse]) -> float:
    """Potencia máxima simultánea de una lista de asignaciones."""
    active: list[tuple[object, object, float]] = []
    for item in assignments:
        start = scheduler.parse_time(item.startTime)
        end = scheduler.parse_time(item.endTime)
        if start is not None and end is not None:
            active.append((start, end, item.powerKw))
    points = [item[0] for item in active]
    return max(
        sum(power for start, end, power in active if start <= point < end)
        for point in points
    )


def test_one_request_fits_exactly() -> None:
    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, [request(1, "2026-12-01T09:00:00", 60)], [charger(3, 22.0)]
    )

    assert len(assignments) == 1
    assert assignments[0].powerKw == 22.0
    assert unassigned == []


def test_two_simultaneous_requests_equal_capacity() -> None:
    requests = [
        request(1, "2026-12-01T09:00:00", 60),
        request(2, "2026-12-01T09:00:00", 60),
    ]

    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, requests, [charger(3, 11.0), charger(4, 11.0)]
    )

    assert len(assignments) == 2
    assert unassigned == []
    assert peak_of(assignments) <= 22.0


def test_two_simultaneous_requests_exceed_capacity() -> None:
    requests = [
        request(1, "2026-12-01T09:00:00", 60),
        request(2, "2026-12-01T09:00:00", 60),
    ]

    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, requests, [charger(3, 15.0), charger(4, 15.0)]
    )

    assert [item.requestId for item in assignments] == [1]
    assert unassigned[0].requestId == 2
    assert unassigned[0].reason == "sin potencia disponible"


def test_three_requests_with_partial_overlaps() -> None:
    requests = [
        request(1, "2026-12-01T09:00:00", 60),
        request(2, "2026-12-01T09:30:00", 90),
        request(3, "2026-12-01T10:30:00", 60),
    ]

    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, requests, [charger(3, 10.0), charger(4, 8.0), charger(5, 5.0)]
    )

    assert [item.requestId for item in assignments] == [1, 2, 3]
    assert unassigned == []
    assert peak_of(assignments) <= 22.0


def test_consecutive_requests_reuse_charger_and_capacity() -> None:
    requests = [
        request(1, "2026-12-01T09:00:00", 60),
        request(2, "2026-12-01T10:00:00", 60),
    ]

    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, requests, [charger(3, 11.0)]
    )

    assert [item.chargerId for item in assignments] == [3, 3]
    assert unassigned == []


def test_partially_overlapping_requests_share_no_charger() -> None:
    requests = [
        request(1, "2026-12-01T09:00:00", 60),
        request(2, "2026-12-01T09:30:00", 60),
    ]

    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, requests, [charger(3, 11.0)]
    )

    assert [item.requestId for item in assignments] == [1]
    assert unassigned[0].reason == "sin cargador disponible"


def test_individual_power_above_site_limit_is_rejected() -> None:
    assignments, unassigned = scheduler.build_schedule(
        1, 22.0, [request(1, "2026-12-01T09:00:00", 60)], [charger(3, 30.0)]
    )

    assert assignments == []
    assert unassigned[0].reason == "potencia individual superior al límite del sitio"


def test_capacity_is_never_exceeded_at_any_instant() -> None:
    requests = [
        request(1, "2026-12-01T09:00:00", 120),
        request(2, "2026-12-01T09:30:00", 60),
        request(3, "2026-12-01T10:30:00", 60),
        request(4, "2026-12-01T11:00:00", 60),
    ]

    assignments, _ = scheduler.build_schedule(
        1,
        22.0,
        requests,
        [charger(3, 11.0), charger(4, 8.0), charger(5, 5.0)],
    )

    assert assignments
    assert peak_of(assignments) <= 22.0


def setup_live_site(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, max_power: float
) -> dict[str, object]:
    """Prepara un sitio simulado con dos cargadores de 11 kW y un vehículo."""
    site: dict[str, object] = {
        "id": 1,
        "name": "Sitio Centro",
        "location": "Av. 12",
        "maxPowerKw": max_power,
    }
    monkeypatch.setattr(sites_client, "check_site", lambda *_: "exists")
    monkeypatch.setattr(sites_client, "fetch_site", lambda *_: ("exists", dict(site)))
    monkeypatch.setattr(
        sites_client,
        "fetch_chargers",
        lambda *_: ("exists", [charger(3, 11.0), charger(4, 11.0)]),
    )
    client.post(
        "/vehicles",
        json={
            "plate": "1234-ABC",
            "model": "Renault Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": "driver-1",
        },
    )
    return site


def add_two_simultaneous_requests(client: TestClient) -> None:
    for _ in range(2):
        response = client.post(
            "/requests",
            json={
                "vehicleId": 1,
                "siteId": 1,
                "startTime": "2026-12-01T09:00:00",
                "durationMin": 60,
            },
        )
        assert response.status_code == 201


def test_regeneration_revalidates_assignments_after_capacity_drop(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si baja maxPowerKw, el horario anterior se recalcula por completo."""
    site = setup_live_site(client, monkeypatch, 22.0)
    add_two_simultaneous_requests(client)

    first = client.post("/schedules/generate", json={"siteId": 1}).json()
    assert len(first["assignments"]) == 2

    site["maxPowerKw"] = 15.0
    second_response = client.post("/schedules/generate", json={"siteId": 1})
    second = second_response.json()

    assert second_response.status_code == 200
    assert len(second["assignments"]) == 1
    assert second["unassigned"][0]["reason"] == "sin potencia disponible"
    assert client.get("/schedules/1").json() == second

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        assignments = connection.execute(
            "SELECT requestId FROM schedule_assignments"
        ).fetchall()
        unassigned = connection.execute(
            "SELECT requestId FROM schedule_unassigned"
        ).fetchall()
    assert len(assignments) == 1
    assert len(unassigned) == 1


def test_previously_unassigned_requests_are_reevaluated(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Una solicitud rechazada puede asignarse si vuelve a haber capacidad."""
    site = setup_live_site(client, monkeypatch, 15.0)
    add_two_simultaneous_requests(client)

    limited = client.post("/schedules/generate", json={"siteId": 1}).json()
    assert len(limited["assignments"]) == 1
    assert len(limited["unassigned"]) == 1

    site["maxPowerKw"] = 22.0
    restored = client.post("/schedules/generate", json={"siteId": 1}).json()

    assert len(restored["assignments"]) == 2
    assert restored["unassigned"] == []


@pytest.fixture
def sites_limited(monkeypatch: pytest.MonkeyPatch) -> None:
    """Simula un sitio de 22 kW con dos cargadores de 15 kW."""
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
            [charger(3, 15.0), charger(4, 15.0)],
        ),
    )


def test_power_limited_schedule_persists_and_is_idempotent(
    client: TestClient, tmp_path: Path, sites_limited: None
) -> None:
    """El resultado guardado respeta el límite y no se duplica al regenerar."""
    client.post(
        "/vehicles",
        json={
            "plate": "1234-ABC",
            "model": "Renault Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": "driver-1",
        },
    )
    for _ in range(2):
        response = client.post(
            "/requests",
            json={
                "vehicleId": 1,
                "siteId": 1,
                "startTime": "2026-12-01T09:00:00",
                "durationMin": 60,
            },
        )
        assert response.status_code == 201

    first = client.post("/schedules/generate", json={"siteId": 1}).json()
    second = client.post("/schedules/generate", json={"siteId": 1}).json()

    assert first == second
    assert len(first["assignments"]) == 1
    assert len(first["unassigned"]) == 1

    with sqlite3.connect(tmp_path / "charging.db") as connection:
        assignments = connection.execute(
            "SELECT requestId, powerKw FROM schedule_assignments"
        ).fetchall()
        unassigned = connection.execute(
            "SELECT requestId, reason FROM schedule_unassigned"
        ).fetchall()

    assert len(assignments) == 1
    assert len(unassigned) == 1
    assert assignments[0][1] <= 22.0
