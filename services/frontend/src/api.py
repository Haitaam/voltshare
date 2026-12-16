"""Cliente HTTP centralizado para los servicios de VoltShare.

Expone GET, POST, PATCH y DELETE sobre las URL base configuradas por entorno.
Nunca devuelve excepciones internas: todo error se transforma en un mensaje
comprensible para la interfaz.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import httpx

TIMEOUT_SECONDS = 2.0

_SERVICES = {
    "sites": ("SITES_SERVICE_URL", "http://localhost:8001", "Sites Service"),
    "charging": (
        "CHARGING_SERVICE_URL",
        "http://localhost:8002",
        "Charging Service",
    ),
}

_client: httpx.Client | None = None


@dataclass(frozen=True)
class ApiResult:
    """Resultado de una llamada, seguro para mostrar en la interfaz."""

    ok: bool
    data: Any | None = None
    error: str | None = None
    status_code: int | None = None


def set_client(client: httpx.Client | None) -> None:
    """Sustituye el cliente HTTP; útil en pruebas con MockTransport."""
    global _client
    _client = client


def _get_client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=TIMEOUT_SECONDS)
    return _client


def _service_config(service: str) -> tuple[str, str] | None:
    config = _SERVICES.get(service)
    if config is None:
        return None
    env_name, default, label = config
    return os.getenv(env_name, default).rstrip("/"), label


def is_iso_datetime(value: str) -> bool:
    """Comprueba que el texto tenga fecha y hora ISO 8601 interpretables."""
    if "T" not in value:
        return False
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def _friendly_error(status_code: int, payload: object) -> str:
    """Extrae un mensaje de usuario del sobre de error acordado."""
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict) and isinstance(error.get("message"), str):
            return error["message"]
    if status_code == 503:
        return "El servicio no está disponible en este momento."
    if status_code == 404:
        return "No se encontró el recurso solicitado."
    if status_code == 409:
        return "La operación entra en conflicto con los datos actuales."
    if status_code in (400, 422):
        return "Los datos enviados no son válidos."
    return f"El servicio devolvió un error (código {status_code})."


def request(
    method: str,
    service: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
) -> ApiResult:
    """Realiza una petición HTTP y devuelve un resultado sin excepciones."""
    config = _service_config(service)
    if config is None:
        return ApiResult(ok=False, error="Servicio desconocido.")
    base_url, label = config
    url = f"{base_url}{path}"

    try:
        response = _get_client().request(
            method, url, params=params, json=body
        )
    except httpx.TimeoutException:
        return ApiResult(ok=False, error=f"{label} tardó demasiado en responder.")
    except httpx.RequestError:
        return ApiResult(
            ok=False,
            error=f"No se pudo conectar con {label}. Comprueba que esté en ejecución.",
        )

    if 200 <= response.status_code < 300:
        try:
            data = response.json()
        except ValueError:
            return ApiResult(
                ok=False,
                error="La respuesta del servicio no tiene un formato válido.",
                status_code=response.status_code,
            )
        return ApiResult(ok=True, data=data, status_code=response.status_code)

    try:
        payload = response.json()
    except ValueError:
        payload = None
    return ApiResult(
        ok=False,
        error=_friendly_error(response.status_code, payload),
        status_code=response.status_code,
    )


def get(
    service: str, path: str, params: dict[str, Any] | None = None
) -> ApiResult:
    """Petición GET."""
    return request("GET", service, path, params=params)


def post(service: str, path: str, body: dict[str, Any] | None = None) -> ApiResult:
    """Petición POST con cuerpo JSON opcional."""
    return request("POST", service, path, body=body)


def patch(service: str, path: str, body: dict[str, Any] | None = None) -> ApiResult:
    """Petición PATCH con cuerpo JSON opcional."""
    return request("PATCH", service, path, body=body)


def delete(
    service: str, path: str, params: dict[str, Any] | None = None
) -> ApiResult:
    """Petición DELETE."""
    return request("DELETE", service, path, params=params)


def health(service: str) -> ApiResult:
    """Consulta el endpoint /health del servicio indicado."""
    return get(service, "/health")


def list_sites() -> ApiResult:
    """Obtiene todos los sitios (GET /sites)."""
    return get("sites", "/sites")


def create_site(
    *, name: str, location: str, max_power_kw: float
) -> ApiResult:
    """Crea un sitio con los campos obligatorios del contrato."""
    return post(
        "sites",
        "/sites",
        {"name": name, "location": location, "maxPowerKw": max_power_kw},
    )


def update_site_power(site_id: int, max_power_kw: float) -> ApiResult:
    """Actualiza el límite de potencia (PATCH /sites/{siteId}/power)."""
    return patch(
        "sites",
        f"/sites/{site_id}/power",
        {"maxPowerKw": max_power_kw},
    )


def list_chargers(site_id: int) -> ApiResult:
    """Lista los cargadores de un sitio (GET /sites/{siteId}/chargers)."""
    return get("sites", f"/sites/{site_id}/chargers")


def register_charger(site_id: int, nominal_power_kw: float) -> ApiResult:
    """Registra un cargador en un sitio (POST /sites/{siteId}/chargers)."""
    return post(
        "sites",
        f"/sites/{site_id}/chargers",
        {"nominalPowerKw": nominal_power_kw},
    )


def _clean_params(**values: Any) -> dict[str, Any] | None:
    """Descarta filtros vacíos antes de enviarlos como query params."""
    params = {key: value for key, value in values.items() if value not in (None, "")}
    return params or None


def generate_schedule(site_id: int) -> ApiResult:
    """Genera el horario de un sitio (POST /schedules/generate)."""
    return post("charging", "/schedules/generate", {"siteId": site_id})


def get_schedule(site_id: int) -> ApiResult:
    """Consulta el último horario de un sitio (GET /schedules/{siteId})."""
    return get("charging", f"/schedules/{site_id}")


def get_site_summary(site_id: int) -> ApiResult:
    """Consulta el resumen de uso de un sitio (GET /summaries/{siteId})."""
    return get("charging", f"/summaries/{site_id}")


def list_vehicles(driver_id: str | None = None) -> ApiResult:
    """Lista vehículos, opcionalmente filtrados por conductor."""
    return get("charging", "/vehicles", params=_clean_params(driverId=driver_id))


def register_vehicle(
    *,
    plate: str,
    model: str,
    battery_capacity_kwh: float,
    driver_id: str,
) -> ApiResult:
    """Registra un vehículo con los campos obligatorios del contrato."""
    return post(
        "charging",
        "/vehicles",
        {
            "plate": plate,
            "model": model,
            "batteryCapacityKwh": battery_capacity_kwh,
            "driverId": driver_id,
        },
    )


def list_requests(
    driver_id: str | None = None, site_id: int | None = None
) -> ApiResult:
    """Lista solicitudes con filtros opcionales por conductor y sitio."""
    return get(
        "charging",
        "/requests",
        params=_clean_params(driverId=driver_id, siteId=site_id),
    )


def create_request(
    *,
    vehicle_id: int,
    site_id: int,
    start_time: str,
    duration_min: int,
) -> ApiResult:
    """Crea una solicitud de recarga con los campos del contrato."""
    return post(
        "charging",
        "/requests",
        {
            "vehicleId": vehicle_id,
            "siteId": site_id,
            "startTime": start_time,
            "durationMin": duration_min,
        },
    )


def list_sessions(
    driver_id: str | None = None, site_id: int | None = None
) -> ApiResult:
    """Lista sesiones con filtros opcionales por conductor y sitio."""
    return get(
        "charging",
        "/sessions",
        params=_clean_params(driverId=driver_id, siteId=site_id),
    )


def cancel_session(session_id: int) -> ApiResult:
    """Cancela una sesión programada (DELETE /sessions/{sessionId})."""
    return delete("charging", f"/sessions/{session_id}")
