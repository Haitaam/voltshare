"""Aplicación FastAPI del servicio Charging."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from . import scheduler, sites_client
from .config import Settings, get_settings
from .db import (
    cancel_session,
    fetch_active_sessions_for_site,
    fetch_requests,
    fetch_requests_for_site,
    fetch_schedule,
    fetch_session,
    fetch_sessions,
    fetch_vehicle,
    fetch_vehicles,
    init_db,
    insert_request,
    insert_vehicle,
    replace_schedule,
)
from .models import (
    CancellationResponse,
    ChargingRequestCreate,
    PowerSlot,
    RequestResponse,
    ScheduleGenerateRequest,
    ScheduleResponse,
    SessionResponse,
    SiteSummaryResponse,
    VehicleCreate,
    VehicleResponse,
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


def conflict_error(plate: str) -> JSONResponse:
    """Devuelve un 409 cuando la matrícula ya existe."""
    return error_response(
        409,
        "CONFLICT",
        f"Matrícula {plate} ya registrada",
        "plate",
        "matrícula duplicada",
    )


def not_found_error(site_id: int) -> JSONResponse:
    """Devuelve un 404 cuando el sitio consultado no existe."""
    return error_response(404, "NOT_FOUND", f"Sitio {site_id} no encontrado")


def unavailable_error() -> JSONResponse:
    """Devuelve un 503 cuando no se puede consultar Sites Service."""
    return error_response(
        503,
        "SITES_UNAVAILABLE",
        "No se pudo consultar Sites Service; no se ha guardado la solicitud",
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construye la aplicación con la configuración indicada."""
    effective_settings = settings or get_settings()
    application = FastAPI(
        title="VoltShare Charging Service",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = effective_settings

    @application.get("/health")
    def health() -> dict[str, str]:
        """Devuelve el estado básico del servicio."""
        return {"service": "charging", "status": "ok"}

    @application.post("/vehicles", response_model=VehicleResponse, status_code=201)
    def register_vehicle(payload: VehicleCreate) -> VehicleResponse | JSONResponse:
        """Registra un vehículo simulado con su conductor."""
        vehicle = insert_vehicle(effective_settings.database_path, payload)
        if vehicle is None:
            return conflict_error(payload.plate)
        return vehicle

    @application.get("/vehicles", response_model=list[VehicleResponse])
    def list_vehicles(driverId: str | None = None) -> list[VehicleResponse]:
        """Devuelve los vehículos registrados, opcionalmente por conductor."""
        return fetch_vehicles(effective_settings.database_path, driverId)

    @application.post("/requests", response_model=RequestResponse, status_code=201)
    def create_request(payload: ChargingRequestCreate) -> RequestResponse | JSONResponse:
        """Registra una solicitud de recarga en estado pendiente."""
        if fetch_vehicle(effective_settings.database_path, payload.vehicleId) is None:
            return error_response(
                400,
                "VALIDATION_ERROR",
                f"Vehículo {payload.vehicleId} no encontrado",
                "vehicleId",
                "no existe",
            )

        try:
            site_status = sites_client.check_site(
                effective_settings.sites_service_url, payload.siteId
            )
        except httpx.HTTPError:
            site_status = "unavailable"

        if site_status == "missing":
            return not_found_error(payload.siteId)
        if site_status == "unavailable":
            return unavailable_error()

        return insert_request(effective_settings.database_path, payload)

    @application.get("/requests", response_model=list[RequestResponse])
    def list_requests(
        driverId: str | None = None, siteId: int | None = None
    ) -> list[RequestResponse]:
        """Devuelve las solicitudes, con filtros opcionales por conductor o sitio."""
        return fetch_requests(effective_settings.database_path, driverId, siteId)

    @application.post("/schedules/generate", response_model=ScheduleResponse)
    def generate_schedule(
        payload: ScheduleGenerateRequest,
    ) -> ScheduleResponse | JSONResponse:
        """Recalcula el horario completo de un sitio con la capacidad actual."""
        base_url = effective_settings.sites_service_url
        try:
            site_status, site = sites_client.fetch_site(base_url, payload.siteId)
        except httpx.HTTPError:
            return unavailable_error()
        if site_status == "missing":
            return not_found_error(payload.siteId)
        if site_status == "unavailable" or site is None:
            return unavailable_error()

        try:
            charger_status, chargers = sites_client.fetch_chargers(
                base_url, payload.siteId
            )
        except httpx.HTTPError:
            return unavailable_error()
        if charger_status == "missing":
            return not_found_error(payload.siteId)
        if charger_status == "unavailable":
            return unavailable_error()

        max_power = float(site.get("maxPowerKw", 0))
        requests = [
            request
            for request in fetch_requests_for_site(
                effective_settings.database_path, payload.siteId
            )
            if request.status != "cancelada"
        ]
        assignments, unassigned = scheduler.build_schedule(
            payload.siteId,
            max_power,
            requests,
            chargers,
        )
        replace_schedule(
            effective_settings.database_path,
            payload.siteId,
            assignments,
            unassigned,
            datetime.now(timezone.utc).isoformat(),
        )
        schedule = fetch_schedule(effective_settings.database_path, payload.siteId)
        return schedule if schedule is not None else ScheduleResponse(
            siteId=payload.siteId, assignments=[], unassigned=[]
        )

    @application.get("/schedules/{siteId}", response_model=ScheduleResponse)
    def get_schedule(siteId: int) -> ScheduleResponse | JSONResponse:
        """Devuelve el último horario generado para el sitio."""
        schedule = fetch_schedule(effective_settings.database_path, siteId)
        if schedule is None:
            return error_response(
                404, "NOT_FOUND", f"No hay horario para el sitio {siteId}"
            )
        return schedule

    @application.get("/sessions", response_model=list[SessionResponse])
    def list_sessions(
        driverId: str | None = None, siteId: int | None = None
    ) -> list[SessionResponse]:
        """Lista las sesiones del conductor o del sitio indicados."""
        return fetch_sessions(effective_settings.database_path, driverId, siteId)

    @application.delete("/sessions/{sessionId}", response_model=CancellationResponse)
    def cancel(sessionId: int) -> CancellationResponse | JSONResponse:
        """Cancela una sesión programada y libera su potencia reservada."""
        session = fetch_session(effective_settings.database_path, sessionId)
        if session is None:
            return error_response(
                404, "NOT_FOUND", f"Sesión {sessionId} no encontrada"
            )
        if session.status != "programada":
            return error_response(
                409, "CONFLICT", "La sesión no estaba programada"
            )
        cancel_session(
            effective_settings.database_path, sessionId, session.requestId
        )
        return CancellationResponse(id=sessionId, status="cancelada")

    @application.get("/summaries/{siteId}", response_model=SiteSummaryResponse)
    def get_site_summary(siteId: int) -> SiteSummaryResponse | JSONResponse:
        """Resume la potencia usada y los cargadores ocupados del sitio."""
        base_url = effective_settings.sites_service_url
        try:
            status, site = sites_client.fetch_site(base_url, siteId)
        except httpx.HTTPError:
            return unavailable_error()
        if status == "missing":
            return not_found_error(siteId)
        if status == "unavailable" or site is None:
            return unavailable_error()

        max_power = float(site.get("maxPowerKw", 0))
        active = fetch_active_sessions_for_site(
            effective_settings.database_path, siteId
        )

        intervals: list[tuple[datetime, datetime, float]] = []
        boundaries: dict[datetime, str] = {}
        for item in active:
            start_text = str(item["startTime"])
            end_text = str(item["endTime"])
            start = scheduler.parse_time(start_text)
            end = scheduler.parse_time(end_text)
            if start is not None and end is not None:
                intervals.append((start, end, float(item["powerKw"])))
                boundaries[start] = start_text
                boundaries[end] = end_text

        slots: list[PowerSlot] = []
        for moment in sorted(boundaries):
            used = sum(
                power
                for item_start, item_end, power in intervals
                if item_start <= moment < item_end
            )
            slots.append(
                PowerSlot(
                    startTime=boundaries[moment],
                    usedPowerKw=used,
                    freePowerKw=max_power - used,
                )
            )

        busy_chargers = sorted({int(item["chargerId"]) for item in active})
        return SiteSummaryResponse(
            siteId=siteId, slots=slots, busyChargers=busy_chargers
        )

    return application


app = create_app()
