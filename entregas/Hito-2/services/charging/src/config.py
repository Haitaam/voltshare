"""Configuración del servicio Charging leída de variables de entorno."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Valores necesarios para arrancar el servicio Charging."""

    host: str
    port: int
    database_path: str
    sites_service_url: str


def get_settings() -> Settings:
    """Devuelve la configuración, con valores por defecto para ejecución local."""
    return Settings(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8002")),
        database_path=os.getenv("DATABASE_PATH", "charging.db"),
        sites_service_url=os.getenv("SITES_SERVICE_URL", "http://localhost:8001"),
    )
