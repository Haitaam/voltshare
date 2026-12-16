"""Pruebas del cliente REST hacia Sites Service."""

import httpx
import pytest

from services.charging.src import sites_client

BASE = "http://sites-test:8001"


def test_existing_site_returns_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un 200 de Sites se interpreta como sitio existente."""
    monkeypatch.setattr(
        httpx, "get", lambda *_args, **_kwargs: httpx.Response(200, json={"id": 1})
    )

    assert sites_client.check_site(BASE, 1) == "exists"


def test_404_returns_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un 404 se interpreta como sitio inexistente."""
    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: httpx.Response(404))

    assert sites_client.check_site(BASE, 999) == "missing"


def test_server_error_returns_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cualquier otra respuesta se considera indisponibilidad."""
    monkeypatch.setattr(httpx, "get", lambda *_args, **_kwargs: httpx.Response(500))

    assert sites_client.check_site(BASE, 1) == "unavailable"


def test_timeout_returns_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un timeout se transforma en unavailable."""

    def raise_timeout(*_args: object, **_kwargs: object) -> httpx.Response:
        raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(httpx, "get", raise_timeout)

    assert sites_client.check_site(BASE, 1) == "unavailable"


def test_connection_error_returns_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un error de conexión se transforma en unavailable."""

    def raise_error(*_args: object, **_kwargs: object) -> httpx.Response:
        raise httpx.ConnectError("no hay conexión")

    monkeypatch.setattr(httpx, "get", raise_error)

    assert sites_client.check_site(BASE, 1) == "unavailable"
