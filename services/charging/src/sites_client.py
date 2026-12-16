"""Cliente REST de Charging Service hacia Sites Service."""

from __future__ import annotations

import httpx

TIMEOUT_SECONDS = 2.0


def check_site(base_url: str, site_id: int, timeout: float = TIMEOUT_SECONDS) -> str:
    """Comprueba si un sitio existe devolviendo: exists, missing o unavailable."""
    url = f"{base_url.rstrip('/')}/sites/{site_id}"
    try:
        response = httpx.get(url, timeout=timeout)
    except httpx.TimeoutException:
        return "unavailable"
    except httpx.HTTPError:
        return "unavailable"

    if response.status_code == 200:
        return "exists"
    if response.status_code == 404:
        return "missing"
    return "unavailable"


def _get(url: str, timeout: float) -> tuple[str, object]:
    """Hace una GET y devuelve (estado, cuerpo) con el mismo vocabulario."""
    try:
        response = httpx.get(url, timeout=timeout)
    except (httpx.TimeoutException, httpx.HTTPError):
        return "unavailable", None

    if response.status_code == 200:
        try:
            return "exists", response.json()
        except ValueError:
            return "unavailable", None
    if response.status_code == 404:
        return "missing", None
    return "unavailable", None


def fetch_site(
    base_url: str, site_id: int, timeout: float = TIMEOUT_SECONDS
) -> tuple[str, dict[str, object] | None]:
    """Obtiene los datos del sitio desde Sites Service."""
    status, body = _get(f"{base_url.rstrip('/')}/sites/{site_id}", timeout)
    if status == "exists" and isinstance(body, dict):
        return status, body
    return status, None


def fetch_chargers(
    base_url: str, site_id: int, timeout: float = TIMEOUT_SECONDS
) -> tuple[str, list[dict[str, object]]]:
    """Obtiene los cargadores del sitio desde Sites Service."""
    status, body = _get(f"{base_url.rstrip('/')}/sites/{site_id}/chargers", timeout)
    if status == "exists" and isinstance(body, list):
        return status, [item for item in body if isinstance(item, dict)]
    return status, []
