"""Acceso a SQLite del servicio Charging."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from .models import (
    AssignmentResponse,
    ChargingRequestCreate,
    RequestResponse,
    ScheduleResponse,
    SessionResponse,
    UnassignedResponse,
    VehicleCreate,
    VehicleResponse,
)


def connect(database_path: str) -> sqlite3.Connection:
    """Abre la base de datos y crea el directorio si hace falta."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def vehicle_from_row(row: sqlite3.Row) -> VehicleResponse:
    """Convierte una fila de SQLite en la respuesta acordada."""
    return VehicleResponse(
        id=row["id"],
        plate=row["plate"],
        model=row["model"],
        batteryCapacityKwh=row["batteryCapacityKwh"],
        driverId=row["driverId"],
    )


def request_from_row(row: sqlite3.Row) -> RequestResponse:
    """Convierte una fila de SQLite en la respuesta de solicitud acordada."""
    return RequestResponse(
        id=row["id"],
        vehicleId=row["vehicleId"],
        siteId=row["siteId"],
        startTime=row["startTime"],
        durationMin=row["durationMin"],
        status=row["status"],
    )


def session_from_row(row: sqlite3.Row) -> SessionResponse:
    """Convierte una asignación en la sesión acordada en el contrato."""
    return SessionResponse(
        id=row["id"],
        requestId=row["requestId"],
        siteId=row["siteId"],
        chargerId=row["chargerId"],
        startTime=row["startTime"],
        endTime=row["endTime"],
        status=row["status"],
    )


def init_db(database_path: str) -> None:
    """Crea las tablas del servicio Charging si no existen."""
    with closing(connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plate TEXT NOT NULL UNIQUE,
                    model TEXT NOT NULL,
                    batteryCapacityKwh REAL NOT NULL,
                    driverId TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS charging_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vehicleId INTEGER NOT NULL,
                    siteId INTEGER NOT NULL,
                    startTime TEXT NOT NULL,
                    durationMin INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pendiente',
                    FOREIGN KEY (vehicleId) REFERENCES vehicles(id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schedules (
                    siteId INTEGER PRIMARY KEY,
                    generatedAt TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schedule_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requestId INTEGER NOT NULL UNIQUE,
                    chargerId INTEGER NOT NULL,
                    startTime TEXT NOT NULL,
                    endTime TEXT NOT NULL,
                    powerKw REAL NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schedule_unassigned (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requestId INTEGER NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    reason TEXT NOT NULL
                )
                """
            )


def insert_vehicle(
    database_path: str, vehicle: VehicleCreate
) -> VehicleResponse | None:
    """Guarda un vehículo; None si la matrícula ya está registrada."""
    with closing(connect(database_path)) as connection:
        with connection:
            duplicated = connection.execute(
                "SELECT id FROM vehicles WHERE plate = ?", (vehicle.plate,)
            ).fetchone()
            if duplicated is not None:
                return None
            cursor = connection.execute(
                """
                INSERT INTO vehicles (plate, model, batteryCapacityKwh, driverId)
                VALUES (?, ?, ?, ?)
                """,
                (
                    vehicle.plate,
                    vehicle.model,
                    vehicle.batteryCapacityKwh,
                    vehicle.driverId,
                ),
            )
            row = connection.execute(
                """
                SELECT id, plate, model, batteryCapacityKwh, driverId
                FROM vehicles WHERE id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
    return vehicle_from_row(row) if row is not None else None


def fetch_vehicle(database_path: str, vehicle_id: int) -> VehicleResponse | None:
    """Devuelve un vehículo por su identificador; None si no existe."""
    with closing(connect(database_path)) as connection:
        row = connection.execute(
            """
            SELECT id, plate, model, batteryCapacityKwh, driverId
            FROM vehicles WHERE id = ?
            """,
            (vehicle_id,),
        ).fetchone()
    return vehicle_from_row(row) if row is not None else None


def fetch_vehicles(
    database_path: str, driver_id: str | None = None
) -> list[VehicleResponse]:
    """Devuelve los vehículos, opcionalmente filtrados por conductor."""
    with closing(connect(database_path)) as connection:
        if driver_id is None:
            rows = connection.execute(
                """
                SELECT id, plate, model, batteryCapacityKwh, driverId
                FROM vehicles ORDER BY id
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, plate, model, batteryCapacityKwh, driverId
                FROM vehicles WHERE driverId = ? ORDER BY id
                """,
                (driver_id,),
            ).fetchall()
    return [vehicle_from_row(row) for row in rows]


def insert_request(
    database_path: str, request: ChargingRequestCreate
) -> RequestResponse:
    """Guarda una solicitud pendiente y devuelve la fila creada."""
    with closing(connect(database_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO charging_requests
                    (vehicleId, siteId, startTime, durationMin, status)
                VALUES (?, ?, ?, ?, 'pendiente')
                """,
                (
                    request.vehicleId,
                    request.siteId,
                    request.startTime,
                    request.durationMin,
                ),
            )
            row = connection.execute(
                """
                SELECT id, vehicleId, siteId, startTime, durationMin, status
                FROM charging_requests WHERE id = ?
                """,
                (cursor.lastrowid,),
            ).fetchone()
    return request_from_row(row)


def fetch_requests(
    database_path: str,
    driver_id: str | None = None,
    site_id: int | None = None,
) -> list[RequestResponse]:
    """Devuelve las solicitudes, con filtros opcionales por conductor o sitio."""
    conditions: list[str] = []
    params: list[object] = []
    if driver_id is not None:
        conditions.append("v.driverId = ?")
        params.append(driver_id)
    if site_id is not None:
        conditions.append("r.siteId = ?")
        params.append(site_id)

    query = """
        SELECT r.id, r.vehicleId, r.siteId, r.startTime, r.durationMin, r.status
        FROM charging_requests AS r
        JOIN vehicles AS v ON v.id = r.vehicleId
    """
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY r.id"

    with closing(connect(database_path)) as connection:
        rows = connection.execute(query, params).fetchall()
    return [request_from_row(row) for row in rows]


def fetch_requests_for_site(
    database_path: str, site_id: int
) -> list[RequestResponse]:
    """Devuelve todas las solicitudes de un sitio, ordenadas por identificador."""
    with closing(connect(database_path)) as connection:
        rows = connection.execute(
            """
            SELECT id, vehicleId, siteId, startTime, durationMin, status
            FROM charging_requests WHERE siteId = ? ORDER BY id
            """,
            (site_id,),
        ).fetchall()
    return [request_from_row(row) for row in rows]


def replace_schedule(
    database_path: str,
    site_id: int,
    assignments: list[AssignmentResponse],
    unassigned: list[UnassignedResponse],
    generated_at: str,
) -> None:
    """Sustituye el horario completo de un sitio en una sola transacción.

    Si cualquier operación falla, SQLite hace rollback de todos los cambios:
    el horario anterior y los estados de las solicitudes quedan intactos.
    No elimina solicitudes ni vehículos, solo resultados derivados del horario.
    """
    with closing(connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                DELETE FROM schedule_assignments
                WHERE requestId IN
                (SELECT id FROM charging_requests WHERE siteId = ?)
                AND status <> 'cancelada'
                """,
                (site_id,),
            )
            connection.execute(
                """
                DELETE FROM schedule_unassigned WHERE requestId IN
                (SELECT id FROM charging_requests WHERE siteId = ?)
                """,
                (site_id,),
            )
            connection.execute(
                """
                UPDATE charging_requests SET status = 'pendiente'
                WHERE siteId = ? AND status <> 'cancelada'
                """,
                (site_id,),
            )

            if assignments:
                connection.executemany(
                    """
                    INSERT INTO schedule_assignments
                        (requestId, chargerId, startTime, endTime, powerKw, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            item.requestId,
                            item.chargerId,
                            item.startTime,
                            item.endTime,
                            item.powerKw,
                            item.status,
                        )
                        for item in assignments
                    ],
                )
                connection.executemany(
                    "UPDATE charging_requests SET status = 'programada' WHERE id = ?",
                    [(item.requestId,) for item in assignments],
                )

            if unassigned:
                connection.executemany(
                    """
                    INSERT INTO schedule_unassigned (requestId, status, reason)
                    VALUES (?, ?, ?)
                    """,
                    [(item.requestId, item.status, item.reason) for item in unassigned],
                )
                connection.executemany(
                    "UPDATE charging_requests SET status = 'rechazada' WHERE id = ?",
                    [(item.requestId,) for item in unassigned],
                )

            connection.execute(
                "INSERT OR REPLACE INTO schedules (siteId, generatedAt) VALUES (?, ?)",
                (site_id, generated_at),
            )


def schedule_exists(database_path: str, site_id: int) -> bool:
    """Indica si existe un horario guardado para el sitio."""
    with closing(connect(database_path)) as connection:
        row = connection.execute(
            "SELECT siteId FROM schedules WHERE siteId = ?", (site_id,)
        ).fetchone()
    return row is not None


def fetch_schedule(database_path: str, site_id: int) -> ScheduleResponse | None:
    """Reconstruye el último horario guardado para el sitio."""
    if not schedule_exists(database_path, site_id):
        return None

    with closing(connect(database_path)) as connection:
        assignment_rows = connection.execute(
            """
            SELECT a.requestId, a.chargerId, a.startTime, a.endTime, a.powerKw, a.status
            FROM schedule_assignments AS a
            JOIN charging_requests AS r ON r.id = a.requestId
            WHERE r.siteId = ? AND a.status <> 'cancelada'
            ORDER BY a.startTime, a.requestId
            """,
            (site_id,),
        ).fetchall()
        unassigned_rows = connection.execute(
            """
            SELECT u.requestId, u.status, u.reason
            FROM schedule_unassigned AS u
            JOIN charging_requests AS r ON r.id = u.requestId
            WHERE r.siteId = ?
            ORDER BY u.requestId
            """,
            (site_id,),
        ).fetchall()

    assignments = [
        AssignmentResponse(
            requestId=row["requestId"],
            chargerId=row["chargerId"],
            startTime=row["startTime"],
            endTime=row["endTime"],
            powerKw=row["powerKw"],
            status=row["status"],
        )
        for row in assignment_rows
    ]
    unassigned = [
        UnassignedResponse(
            requestId=row["requestId"],
            status=row["status"],
            reason=row["reason"],
        )
        for row in unassigned_rows
    ]
    return ScheduleResponse(
        siteId=site_id, assignments=assignments, unassigned=unassigned
    )


SESSION_QUERY = """
    SELECT a.id, a.requestId, r.siteId, a.chargerId, a.startTime, a.endTime, a.status
    FROM schedule_assignments AS a
    JOIN charging_requests AS r ON r.id = a.requestId
    JOIN vehicles AS v ON v.id = r.vehicleId
"""


def fetch_sessions(
    database_path: str, driver_id: str | None = None, site_id: int | None = None
) -> list[SessionResponse]:
    """Devuelve las sesiones, opcionalmente filtradas por conductor o sitio."""
    conditions: list[str] = []
    params: list[object] = []
    if driver_id is not None:
        conditions.append("v.driverId = ?")
        params.append(driver_id)
    if site_id is not None:
        conditions.append("r.siteId = ?")
        params.append(site_id)

    query = SESSION_QUERY
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY a.id"

    with closing(connect(database_path)) as connection:
        rows = connection.execute(query, params).fetchall()
    return [session_from_row(row) for row in rows]


def fetch_session(database_path: str, session_id: int) -> SessionResponse | None:
    """Devuelve una sesión por su identificador; None si no existe."""
    with closing(connect(database_path)) as connection:
        row = connection.execute(
            SESSION_QUERY + " WHERE a.id = ?", (session_id,)
        ).fetchone()
    return session_from_row(row) if row is not None else None


def cancel_session(database_path: str, session_id: int, request_id: int) -> None:
    """Marca la sesión y su solicitud como canceladas en una transacción."""
    with closing(connect(database_path)) as connection:
        with connection:
            connection.execute(
                "UPDATE schedule_assignments SET status = 'cancelada' WHERE id = ?",
                (session_id,),
            )
            connection.execute(
                "UPDATE charging_requests SET status = 'cancelada' WHERE id = ?",
                (request_id,),
            )


def fetch_active_sessions_for_site(
    database_path: str, site_id: int
) -> list[dict[str, object]]:
    """Devuelve las sesiones activas del sitio con su potencia y cargador.

    Las sesiones canceladas se excluyen: no consumen potencia ni ocupan
    cargador. La potencia se lee de las asignaciones guardadas en Charging.
    """
    with closing(connect(database_path)) as connection:
        rows = connection.execute(
            """
            SELECT a.startTime, a.endTime, a.powerKw, a.chargerId
            FROM schedule_assignments AS a
            JOIN charging_requests AS r ON r.id = a.requestId
            WHERE r.siteId = ? AND a.status = 'programada'
            ORDER BY a.startTime, a.id
            """,
            (site_id,),
        ).fetchall()
    return [
        {
            "startTime": row["startTime"],
            "endTime": row["endTime"],
            "powerKw": row["powerKw"],
            "chargerId": row["chargerId"],
        }
        for row in rows
    ]
