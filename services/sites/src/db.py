"""Acceso a SQLite del servicio Sites."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from .models import ChargerResponse, SiteCreate, SiteResponse


def connect(database_path: str) -> sqlite3.Connection:
    """Abre la base de datos y crea el directorio si hace falta."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def site_from_row(row: sqlite3.Row) -> SiteResponse:
    """Convierte una fila de SQLite en la respuesta acordada."""
    return SiteResponse(
        id=row["id"],
        name=row["name"],
        location=row["location"],
        maxPowerKw=row["maxPowerKw"],
    )


def charger_from_row(row: sqlite3.Row) -> ChargerResponse:
    """Convierte una fila de SQLite en la respuesta de cargador acordada."""
    return ChargerResponse(
        id=row["id"],
        siteId=row["siteId"],
        nominalPowerKw=row["nominalPowerKw"],
        status=row["status"],
    )


def init_db(database_path: str) -> None:
    """Crea las tablas de sitios y cargadores si no existen."""
    with closing(connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    location TEXT NOT NULL,
                    maxPowerKw REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chargers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    siteId INTEGER NOT NULL,
                    nominalPowerKw REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'disponible',
                    FOREIGN KEY (siteId) REFERENCES sites(id)
                )
                """
            )


def insert_site(database_path: str, site: SiteCreate) -> int:
    """Guarda un sitio y devuelve el identificador generado por SQLite."""
    with closing(connect(database_path)) as connection:
        with connection:
            cursor = connection.execute(
                "INSERT INTO sites (name, location, maxPowerKw) VALUES (?, ?, ?)",
                (site.name, site.location, site.maxPowerKw),
            )
            return int(cursor.lastrowid)


def fetch_sites(database_path: str) -> list[SiteResponse]:
    """Devuelve todos los sitios almacenados, ordenados por identificador."""
    with closing(connect(database_path)) as connection:
        rows = connection.execute(
            "SELECT id, name, location, maxPowerKw FROM sites ORDER BY id"
        ).fetchall()
    return [site_from_row(row) for row in rows]


def fetch_site(database_path: str, site_id: int) -> SiteResponse | None:
    """Devuelve un sitio por su identificador; None si no existe."""
    with closing(connect(database_path)) as connection:
        row = connection.execute(
            "SELECT id, name, location, maxPowerKw FROM sites WHERE id = ?",
            (site_id,),
        ).fetchone()
    return site_from_row(row) if row is not None else None


def update_site_power(
    database_path: str, site_id: int, max_power_kw: float
) -> SiteResponse | None:
    """Actualiza la potencia de un sitio; devuelve None si no existe."""
    with closing(connect(database_path)) as connection:
        with connection:
            cursor = connection.execute(
                "UPDATE sites SET maxPowerKw = ? WHERE id = ?",
                (max_power_kw, site_id),
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                "SELECT id, name, location, maxPowerKw FROM sites WHERE id = ?",
                (site_id,),
            ).fetchone()
    return site_from_row(row) if row is not None else None


def insert_charger(
    database_path: str, site_id: int, nominal_power_kw: float
) -> ChargerResponse | None:
    """Registra un cargador en un sitio; None si el sitio no existe."""
    with closing(connect(database_path)) as connection:
        with connection:
            site = connection.execute(
                "SELECT id FROM sites WHERE id = ?", (site_id,)
            ).fetchone()
            if site is None:
                return None
            cursor = connection.execute(
                """
                INSERT INTO chargers (siteId, nominalPowerKw, status)
                VALUES (?, ?, 'disponible')
                """,
                (site_id, nominal_power_kw),
            )
            row = connection.execute(
                "SELECT id, siteId, nominalPowerKw, status FROM chargers WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
    return charger_from_row(row) if row is not None else None


def fetch_chargers(database_path: str, site_id: int) -> list[ChargerResponse]:
    """Devuelve los cargadores de un sitio, ordenados por identificador."""
    with closing(connect(database_path)) as connection:
        rows = connection.execute(
            """
            SELECT id, siteId, nominalPowerKw, status
            FROM chargers WHERE siteId = ? ORDER BY id
            """,
            (site_id,),
        ).fetchall()
    return [charger_from_row(row) for row in rows]
