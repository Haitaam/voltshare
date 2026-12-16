"""Prueba básica del archivo de entrada de Streamlit."""

from pathlib import Path

ENTRYPOINT = Path(__file__).resolve().parents[1] / "src" / "app.py"


def test_frontend_entrypoint_exists() -> None:
    """Existe el archivo que Streamlit ejecutará."""
    assert ENTRYPOINT.is_file()


def test_frontend_entrypoint_defines_the_app() -> None:
    """El archivo muestra el título y comprueba la salud de los servicios."""
    content = ENTRYPOINT.read_text(encoding="utf-8")

    assert "st.title" in content
    assert "/health" in content
