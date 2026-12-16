"""Pruebas unitarias del cliente API con httpx.MockTransport."""

import json

import httpx
import pytest

from services.frontend.src import api


@pytest.fixture(autouse=True)
def _isolated_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """Aísla variables de entorno y cliente entre pruebas."""
    monkeypatch.setenv("SITES_SERVICE_URL", "http://sites.test")
    monkeypatch.setenv("CHARGING_SERVICE_URL", "http://charging.test")
    yield
    api.set_client(None)


def test_get_success_returns_json() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"service": "sites", "status": "ok"})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.get("sites", "/health")

    assert result.ok is True
    assert result.data == {"service": "sites", "status": "ok"}
    assert seen == ["http://sites.test/health"]


def test_post_sends_json_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert json.loads(request.content) == {"name": "Centro"}
        return httpx.Response(201, json={"id": 1})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.post("sites", "/sites", {"name": "Centro"})

    assert result.ok is True
    assert result.status_code == 201


def test_patch_and_delete_use_expected_methods() -> None:
    methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        return httpx.Response(200, json={})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.patch("charging", "/sites/1/power", {"maxPowerKw": 30.0})
    api.delete("charging", "/sessions/20")

    assert methods == ["PATCH", "DELETE"]


def test_http_error_uses_envelope_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "maxPowerKw debe ser mayor que 0",
                }
            },
        )

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.post("sites", "/sites", {"maxPowerKw": 0})

    assert result.ok is False
    assert result.error == "maxPowerKw debe ser mayor que 0"
    assert result.status_code == 400


def test_unavailable_status_has_friendly_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": {"code": "SITES_UNAVAILABLE"}})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.get("charging", "/schedules/1")

    assert result.ok is False
    assert result.error == "El servicio no está disponible en este momento."


def test_invalid_json_returns_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="no es json")

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.get("sites", "/health")

    assert result.ok is False
    assert "formato válido" in str(result.error)


def test_connection_error_hides_exception_details() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("detalle interno", request=request)

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.get("charging", "/health")

    assert result.ok is False
    assert "No se pudo conectar" in str(result.error)
    assert "detalle interno" not in str(result.error)


def test_timeout_returns_friendly_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("detalle interno", request=request)

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.health("sites")

    assert result.ok is False
    assert "tardó demasiado" in str(result.error)


def test_health_uses_health_path() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"status": "ok"})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.health("charging")

    assert seen == ["http://charging.test/health"]


def test_unknown_service_is_rejected() -> None:
    result = api.get("desconocido", "/health")

    assert result.ok is False
    assert "desconocido" in str(result.error)


def test_list_sites_uses_sites_base_url() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(
            200,
            json=[
                {
                    "id": 1,
                    "name": "Centro",
                    "location": "Av. Principal 12",
                    "maxPowerKw": 22.0,
                }
            ],
        )

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.list_sites()

    assert result.ok is True
    assert result.data[0]["name"] == "Centro"
    assert seen == ["http://sites.test/sites"]


def test_create_site_sends_contract_fields() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert json.loads(request.content) == {
            "name": "Centro",
            "location": "Av. Principal 12",
            "maxPowerKw": 22.0,
        }
        return httpx.Response(201, json={"id": 1})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.create_site(
        name="Centro", location="Av. Principal 12", max_power_kw=22.0
    )

    assert result.ok is True
    assert result.status_code == 201


def test_update_site_power_uses_patch_and_path() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "PATCH"
        assert str(request.url) == "http://sites.test/sites/7/power"
        assert json.loads(request.content) == {"maxPowerKw": 30.0}
        return httpx.Response(200, json={"id": 7, "maxPowerKw": 30.0})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.update_site_power(7, 30.0)

    assert result.ok is True
    assert result.data["maxPowerKw"] == 30.0


def test_site_error_message_is_preserved() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={"error": {"message": "maxPowerKw debe ser mayor que 0"}},
        )

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.create_site(name="Centro", location="Av. Principal 12", max_power_kw=0)

    assert result.ok is False
    assert result.error == "maxPowerKw debe ser mayor que 0"


def test_list_chargers_uses_site_path() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(
            200,
            json=[
                {
                    "id": 3,
                    "siteId": 5,
                    "nominalPowerKw": 11.0,
                    "status": "disponible",
                }
            ],
        )

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.list_chargers(5)

    assert result.ok is True
    assert result.data[0]["status"] == "disponible"
    assert seen == ["http://sites.test/sites/5/chargers"]


def test_register_charger_sends_contract_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert str(request.url) == "http://sites.test/sites/5/chargers"
        assert json.loads(request.content) == {"nominalPowerKw": 11.0}
        return httpx.Response(201, json={"id": 3, "siteId": 5})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.register_charger(5, 11.0)

    assert result.ok is True
    assert result.status_code == 201


def test_register_charger_preserves_api_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={"error": {"message": "nominalPowerKw debe ser mayor que 0"}},
        )

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.register_charger(5, 0)

    assert result.ok is False
    assert result.error == "nominalPowerKw debe ser mayor que 0"


def test_generate_schedule_sends_site_id() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert str(request.url) == "http://charging.test/schedules/generate"
        assert json.loads(request.content) == {"siteId": 5}
        return httpx.Response(200, json={"siteId": 5, "assignments": []})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.generate_schedule(5)

    assert result.ok is True


def test_get_schedule_uses_site_path() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"siteId": 5, "assignments": []})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.get_schedule(5)

    assert seen == ["http://charging.test/schedules/5"]


def test_get_site_summary_uses_site_path() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"siteId": 5, "slots": []})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.get_site_summary(5)

    assert seen == ["http://charging.test/summaries/5"]


def test_list_vehicles_filters_are_cleaned() -> None:
    seen: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.list_vehicles()
    api.list_vehicles("")
    api.list_vehicles("driver-1")

    assert seen == [{}, {}, {"driverId": "driver-1"}]


def test_register_vehicle_sends_contract_fields() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert json.loads(request.content) == {
            "plate": "1234-ABC",
            "model": "Zoe",
            "batteryCapacityKwh": 52.0,
            "driverId": "driver-1",
        }
        return httpx.Response(201, json={"id": 7})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.register_vehicle(
        plate="1234-ABC",
        model="Zoe",
        battery_capacity_kwh=52.0,
        driver_id="driver-1",
    )

    assert result.ok is True


def test_list_requests_sends_filters() -> None:
    seen: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.list_requests(driver_id="driver-1", site_id=5)

    assert seen == [{"driverId": "driver-1", "siteId": "5"}]


def test_create_request_sends_contract_fields() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content) == {
            "vehicleId": 7,
            "siteId": 5,
            "startTime": "2026-12-01T09:00:00",
            "durationMin": 90,
        }
        return httpx.Response(201, json={"id": 12, "status": "pendiente"})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.create_request(
        vehicle_id=7,
        site_id=5,
        start_time="2026-12-01T09:00:00",
        duration_min=90,
    )

    assert result.ok is True
    assert result.data["status"] == "pendiente"


def test_list_sessions_sends_filters() -> None:
    seen: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    api.list_sessions(driver_id="driver-1", site_id=5)

    assert seen == [{"driverId": "driver-1", "siteId": "5"}]


def test_cancel_session_uses_delete() -> None:
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url)))
        return httpx.Response(200, json={"id": 20, "status": "cancelada"})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.cancel_session(20)

    assert result.ok is True
    assert seen == [("DELETE", "http://charging.test/sessions/20")]


def test_empty_list_is_a_successful_result() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[])

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.list_vehicles()

    assert result.ok is True
    assert result.data == []


def test_conflict_error_message_is_preserved() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            409, json={"error": {"message": "La sesión no estaba programada"}}
        )

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))
    result = api.cancel_session(20)

    assert result.ok is False
    assert result.error == "La sesión no estaba programada"


@pytest.mark.parametrize(
    "value",
    ["2026-12-01T09:00:00", "2026-12-01T09:00", "2026-12-01T09:00:00+00:00"],
)
def test_is_iso_datetime_accepts_valid_values(value: str) -> None:
    assert api.is_iso_datetime(value) is True


@pytest.mark.parametrize(
    "value", ["2026-12-01", "01/12/2026 09:00", "texto", ""]
)
def test_is_iso_datetime_rejects_invalid_values(value: str) -> None:
    assert api.is_iso_datetime(value) is False


def test_requests_can_be_listed_without_sites_or_vehicles() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/sites"):
            return httpx.Response(200, json=[])
        if url.endswith("/vehicles"):
            return httpx.Response(200, json=[])
        if url.endswith("/requests"):
            return httpx.Response(200, json=[{"id": 1, "status": "pendiente"}])
        return httpx.Response(404, json={"error": {"message": "ruta inesperada"}})

    api.set_client(httpx.Client(transport=httpx.MockTransport(handler)))

    assert api.list_sites().data == []
    assert api.list_vehicles().data == []
    result = api.list_requests()

    assert result.ok is True
    assert result.data[0]["id"] == 1
