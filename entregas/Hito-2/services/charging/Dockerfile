# Imagen de producción del microservicio Charging de VoltShare.
# Contexto de construcción esperado: services/charging/

# --- Etapa 1: instalación de dependencias de producción ---
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Se copia primero solo el archivo de dependencias para aprovechar la caché
# de Docker: si cambia el código, esta capa no se reconstruye.
COPY requirements.txt .
# DL3013 no puede inspeccionar requirements.txt; las versiones están fijadas allí.
# hadolint ignore=DL3013
RUN pip install --no-cache-dir -r requirements.txt

# --- Etapa 2: imagen de ejecución ---
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    HOST=0.0.0.0 \
    PORT=8002 \
    DATABASE_PATH=/data/charging.db \
    SITES_SERVICE_URL=http://sites:8001

# Mismo UID/GID que Sites para mantener una convención única. /data será el
# punto de montaje del volumen persistente de SQLite y debe ser escribible
# por el usuario no root.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app app \
    && mkdir -p /data /app \
    && chown -R app:app /data /app

# Solo el entorno virtual ya construido; no se instalan paquetes aquí.
COPY --from=builder --chown=app:app /opt/venv /opt/venv

WORKDIR /app
COPY --chown=app:app src/ ./src/

USER app

EXPOSE 8002

# HOST y PORT se leen de las variables de entorno. DATABASE_PATH y
# SITES_SERVICE_URL los consume directamente la configuración de la app.
CMD ["sh", "-c", "exec uvicorn src.main:app --host \"$HOST\" --port \"$PORT\""]
