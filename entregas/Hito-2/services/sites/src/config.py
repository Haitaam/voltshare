"""Configuración del servicio Sites leída de variables de entorno."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Valores necesarios para arrancar el servicio Sites."""

    host: str
    port: int
    database_path: str


def get_settings() -> Settings:
    """Devuelve la configuración, con valores por defecto para ejecución local."""
    return Settings(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8001")),
        database_path=os.getenv("DATABASE_PATH", "sites.db"),
    )
