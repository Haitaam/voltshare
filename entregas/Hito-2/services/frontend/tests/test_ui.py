"""Pruebas de interfaz con Streamlit AppTest y httpx.MockTransport."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

import httpx
import pytest

pytest.importorskip("streamlit", reason="Streamlit no instalado en este intérprete")

from streamlit.testing.v1 import AppTest  # noqa: E402

ENTRYPOINT = Path(__file__).resolve().parents[1] / "src" / "app.py"

SITE = {
    "id": 1,
    "name": "Centro",
    "location": "Av. Principal 12",
    "maxPowerKw": 50.0,
}


def make_handler(
    *,
    sites: list[dict] | None = None,
    vehicles: list[dict] | None = None,
    requests: list[dict] | None = None,
    sessions: list[dict] | None = None,
    health_ok: bool = True,
) -> Callable[[httpx.Request], httpx.Response]:
    """Construye un transporte simulado para los dos backends."""
    current_sites = [SITE] if sites is None else sites

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path

        if path == "/health":
            if not health_ok:
                return httpx.Response(
                    503,
                    json={
                        "error": {
                            "code": "SITES_UNAVAILABLE",
                            "message": "Servicio no disponible",
                        }
                    },
                )
            service = "sites" if "8001" in str(request.url) else "charging"
            return httpx.Response(200, json={"service": service, "status": "ok"})

        if path == "/sites":
            return httpx.Response(200, json=current_sites)

        if path.endswith("/chargers"):
            return httpx.Response(200, json=[])

        if path == "/vehicles":
            return httpx.Response(200, json=vehicles or [])

        if path == "/requests":
            return httpx.Response(200, json=requests or [])

        if path == "/sessions":
            return httpx.Response(200, json=sessions or [])

        if path.startswith("/schedules/"):
            return httpx.Response(
                404,
                json={
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "No hay horario para el sitio 1",
                    }
                },
            )

        if path.startswith("/summaries/"):
            return httpx.Response(
                200, json={"siteId": 1, "slots": [], "busyChargers": []}
            )

        return httpx.Response(
            404, json={"error": {"code": "NOT_FOUND", "message": "ruta inesperada"}}
        )

    return handler


@pytest.fixture
def run_app(monkeypatch: pytest.MonkeyPatch) -> Callable:
    """Ejecuta app.py con un cliente HTTP simulado."""

    def _run(handler: Callable[[httpx.Request], httpx.Response]) -> AppTest:
        for name in ("api", "services.frontend.src.api"):
            module = sys.modules.get(name)
            if module is not None and hasattr(module, "set_client"):
                module.set_client(None)
        monkeypatch.setenv("SITES_SERVICE_URL", "http://sites.test:8001")
        monkeypatch.setenv("CHARGING_SERVICE_URL", "http://charging.test:8002")
        client = httpx.Client(transport=httpx.MockTransport(handler))
        monkeypatch.setattr(httpx, "Client", lambda *args, **kwargs: client)
        return AppTest.from_file(str(ENTRYPOINT), default_timeout=10).run()

    return _run


def test_app_loads_with_tabs_and_sections(run_app: Callable) -> None:
    at = run_app(make_handler())

    assert len(at.exception) == 0
    assert any("VoltShare" in value for value in at.title.values)
    assert len(at.tabs) == 2

    sections = " | ".join(at.subheader.values)
    for expected in (
        "Estado de los servicios",
        "Listado de sitios",
        "Crear sitio",
        "Actualizar potencia máxima",
        "Cargadores del sitio",
        "Horarios de recarga",
        "Resumen de uso del sitio",
        "Vehículos",
        "Solicitudes de recarga",
        "Sesiones",
    ):
        assert expected in sections


def test_empty_states_are_displayed(run_app: Callable) -> None:
    at = run_app(make_handler(sites=[], vehicles=[], requests=[], sessions=[]))

    messages = " | ".join(at.info.values)
    for expected in (
        "Todavía no hay sitios registrados.",
        "Registra un sitio antes de gestionar cargadores.",
        "No hay vehículos registrados.",
        "No hay solicitudes registradas.",
        "No hay sesiones registradas.",
    ):
        assert expected in messages, messages


def test_chargers_empty_state_with_site(run_app: Callable) -> None:
    at = run_app(make_handler(sites=[SITE]))

    assert any(
        "Este sitio todavía no tiene cargadores registrados." in value
        for value in at.info.values
    )


def test_unavailable_services_show_friendly_error(run_app: Callable) -> None:
    at = run_app(make_handler(health_ok=False))

    errors = " | ".join(at.error.values)
    assert "No disponible" in errors, errors
    assert "Traceback" not in errors


def test_create_site_form_rejects_empty_fields(run_app: Callable) -> None:
    at = run_app(make_handler())

    at.get_by_key("new_site_name").set_value("")
    at.get_by_key("new_site_location").set_value("")
    at.get_by_key("new_site_power").set_value(0.0)
    at = at.form_submit_button[0].click().run()

    assert any("Indica nombre y ubicación" in value for value in at.error.values)


def test_create_site_success_uses_session_state_flag(run_app: Callable) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/sites" and request.method == "POST":
            return httpx.Response(201, json=SITE)
        return make_handler()(request)

    at = run_app(handler)

    at.get_by_key("new_site_name").set_value("Centro")
    at.get_by_key("new_site_location").set_value("Av. Principal 12")
    at.get_by_key("new_site_power").set_value(50.0)
    at = at.form_submit_button[0].click().run()

    assert any("Sitio creado correctamente" in value for value in at.success.values)
