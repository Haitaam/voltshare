"""Aplicación FastAPI del servicio Sites."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .config import Settings, get_settings
from .db import (
    fetch_chargers,
    fetch_site,
    fetch_sites,
    init_db,
    insert_charger,
    insert_site,
    update_site_power,
)
from .models import (
    ChargerCreate,
    ChargerResponse,
    PowerUpdate,
    SiteCreate,
    SiteResponse,
)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Prepara la base de datos cuando arranca la aplicación."""
    init_db(application.state.settings.database_path)
    yield


def error_response(
    status_code: int,
    code: str,
    message: str,
    field: str | None = None,
    issue: str | None = None,
) -> JSONResponse:
    """Construye el sobre de error acordado en la especificación REST."""
    error: dict[str, object] = {"code": code, "message": message}
    if field is not None:
        error["details"] = [{"field": field, "issue": issue or ""}]
    return JSONResponse(status_code=status_code, content={"error": error})


def validation_error(message: str, field: str, issue: str) -> JSONResponse:
    """Devuelve un error de validación de negocio (400)."""
    return error_response(400, "VALIDATION_ERROR", message, field, issue)


def not_found_error(site_id: int) -> JSONResponse:
    """Devuelve un 404 cuando el sitio no existe."""
    return error_response(404, "NOT_FOUND", f"Sitio {site_id} no encontrado")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construye la aplicación con la configuración indicada."""
    effective_settings = settings or get_settings()
    application = FastAPI(
        title="VoltShare Sites Service",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = effective_settings

    @application.get("/health")
    def health() -> dict[str, str]:
        """Devuelve el estado básico del servicio."""
        return {"service": "sites", "status": "ok"}

    @application.get("/sites", response_model=list[SiteResponse])
    def list_sites() -> list[SiteResponse]:
        """Devuelve todos los sitios registrados."""
        return fetch_sites(effective_settings.database_path)

    @application.get("/sites/{siteId}", response_model=SiteResponse)
    def get_site(siteId: int) -> SiteResponse | JSONResponse:
        """Devuelve un sitio concreto por su identificador."""
        site = fetch_site(effective_settings.database_path, siteId)
        if site is None:
            return not_found_error(siteId)
        return site

    @application.post("/sites", response_model=SiteResponse, status_code=201)
    def create_site(payload: SiteCreate) -> SiteResponse | JSONResponse:
        """Crea un sitio con nombre, ubicación y potencia máxima."""
        if payload.maxPowerKw <= 0:
            return validation_error(
                "maxPowerKw debe ser mayor que 0",
                "maxPowerKw",
                "debe ser mayor que 0",
            )

        site_id = insert_site(effective_settings.database_path, payload)
        return SiteResponse(
            id=site_id,
            name=payload.name,
            location=payload.location,
            maxPowerKw=payload.maxPowerKw,
        )

    @application.patch("/sites/{siteId}/power", response_model=SiteResponse)
    def update_power(siteId: int, payload: PowerUpdate) -> SiteResponse | JSONResponse:
        """Actualiza el límite de potencia de un sitio existente."""
        if payload.maxPowerKw <= 0:
            return validation_error(
                "maxPowerKw debe ser mayor que 0",
                "maxPowerKw",
                "debe ser mayor que 0",
            )

        site = update_site_power(
            effective_settings.database_path, siteId, payload.maxPowerKw
        )
        if site is None:
            return not_found_error(siteId)
        return site

    @application.post(
        "/sites/{siteId}/chargers", response_model=ChargerResponse, status_code=201
    )
    def register_charger(
        siteId: int, payload: ChargerCreate
    ) -> ChargerResponse | JSONResponse:
        """Registra un cargador simulado en un sitio existente."""
        if payload.nominalPowerKw <= 0:
            return validation_error(
                "nominalPowerKw debe ser mayor que 0",
                "nominalPowerKw",
                "debe ser mayor que 0",
            )

        if fetch_site(effective_settings.database_path, siteId) is None:
            return not_found_error(siteId)
        charger = insert_charger(
            effective_settings.database_path, siteId, payload.nominalPowerKw
        )
        if charger is None:
            return not_found_error(siteId)
        return charger

    @application.get("/sites/{siteId}/chargers", response_model=list[ChargerResponse])
    def list_chargers(siteId: int) -> list[ChargerResponse] | JSONResponse:
        """Devuelve los cargadores registrados en un sitio existente."""
        if fetch_site(effective_settings.database_path, siteId) is None:
            return not_found_error(siteId)
        return fetch_chargers(effective_settings.database_path, siteId)

    return application


app = create_app()
