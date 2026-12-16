"""Generación determinista de horarios con límite de potencia (US-05 y US-06)."""

from __future__ import annotations

from datetime import datetime, timedelta

from .models import (
    AssignmentResponse,
    RequestResponse,
    UnassignedResponse,
)


def end_time(start_time: str, duration_min: int) -> str | None:
    """Calcula la hora de fin a partir de ISO 8601 y una duración en minutos."""
    start = parse_time(start_time)
    if start is None:
        return None
    return (start + timedelta(minutes=duration_min)).isoformat()


def parse_time(value: str) -> datetime | None:
    """Convierte una hora ISO 8601; None si no es válida."""
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def overlaps(
    start: datetime, end: datetime, other_start: datetime, other_end: datetime
) -> bool:
    """Dos intervalos [inicio, fin) se solapan si comparten algún instante."""
    return start < other_end and other_start < end


def peak_usage(
    start: datetime, end: datetime, active: list[tuple[datetime, datetime, int, float]]
) -> float:
    """Potencia máxima usada en algún instante del intervalo pedido."""
    if start >= end:
        return 0.0
    points = [start] + [
        item_start
        for item_start, item_end, _, _ in active
        if start < item_start < end and item_start < item_end
    ]
    return max(
        sum(power for item_start, item_end, _, power in active if item_start <= point < item_end)
        for point in points
    )


def build_schedule(
    site_id: int,
    max_power_kw: float,
    requests: list[RequestResponse],
    chargers: list[dict[str, object]],
) -> tuple[list[AssignmentResponse], list[UnassignedResponse]]:
    """Asigna cargadores por orden cronológico sin superar `maxPowerKw`.

    Un cargador solo puede atender una sesión cada vez; si los intervalos no
    se solapan, se puede volver a usar. Se comprueba la potencia en cada
    instante del intervalo usando solo las solicitudes recibidas.
    """
    available = sorted(
        (
            charger
            for charger in chargers
            if charger.get("siteId") == site_id
            and charger.get("status") == "disponible"
        ),
        key=lambda item: int(item["id"]),
    )

    active: list[tuple[datetime, datetime, int, float]] = []

    assignments: list[AssignmentResponse] = []
    unassigned: list[UnassignedResponse] = []

    for request in sorted(requests, key=lambda item: (item.startTime, item.id)):
        start = parse_time(request.startTime)
        finish = parse_time(end_time(request.startTime, request.durationMin) or "")
        if start is None or finish is None:
            unassigned.append(
                UnassignedResponse(
                    requestId=request.id,
                    status="rechazada",
                    reason="hora de inicio inválida",
                )
            )
            continue

        peak = peak_usage(start, finish, active)
        suitable = [
            charger
            for charger in available
            if float(charger.get("nominalPowerKw", 0)) <= max_power_kw
        ]

        chosen = None
        for charger in suitable:
            charger_id = int(charger["id"])
            power = float(charger["nominalPowerKw"])
            charger_busy = any(
                charger_id == used_id and overlaps(start, finish, used_start, used_end)
                for used_start, used_end, used_id, _ in active
            )
            if not charger_busy and peak + power <= max_power_kw + 1e-9:
                chosen = (charger, power)
                break

        if chosen is None:
            if not suitable:
                reason = "potencia individual superior al límite del sitio"
            elif peak + min(float(c["nominalPowerKw"]) for c in suitable) > max_power_kw:
                reason = "sin potencia disponible"
            else:
                reason = "sin cargador disponible"
            unassigned.append(
                UnassignedResponse(
                    requestId=request.id, status="rechazada", reason=reason
                )
            )
            continue

        charger, power = chosen
        assignment = AssignmentResponse(
            requestId=request.id,
            chargerId=int(charger["id"]),
            startTime=request.startTime,
            endTime=end_time(request.startTime, request.durationMin) or "",
            powerKw=power,
            status="programada",
        )
        assignments.append(assignment)
        active.append((start, finish, int(charger["id"]), power))

    return assignments, unassigned
