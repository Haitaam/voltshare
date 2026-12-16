# Imagen de producción de la interfaz Streamlit de VoltShare.
# Contexto de construcción esperado: services/frontend/

# --- Etapa 1: instalación de dependencias de producción ---
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app
COPY requirements.txt .
# DL3013 no puede inspeccionar requirements.txt; las versiones están fijadas allí.
# hadolint ignore=DL3013
RUN pip install --no-cache-dir -r requirements.txt

# --- Etapa 2: imagen de ejecución ---
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8501 \
    SITES_SERVICE_URL=http://sites:8001 \
    CHARGING_SERVICE_URL=http://charging:8002

# Mismo UID/GID que los microservicios para mantener la convención del proyecto.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app app \
    && mkdir -p /app \
    && chown -R app:app /app

COPY --from=builder --chown=app:app /opt/venv /opt/venv

WORKDIR /app
COPY --chown=app:app src/ ./src/

USER app

EXPOSE 8501

CMD ["sh", "-c", "exec streamlit run src/app.py --server.address 0.0.0.0 --server.port \"$PORT\" --server.headless true"]
