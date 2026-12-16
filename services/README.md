# Servicios de VoltShare

Aquí viven los tres componentes del MVP: dos microservicios FastAPI (`sites` y `charging`) y la interfaz Streamlit (`frontend`). La arquitectura está en [docs/architecture/architecture.md](../docs/architecture/architecture.md), el stack en [ADR-001](../docs/architecture/ADR-001-technology-stack.md) y el empaquetado en [ADR-002](../docs/architecture/ADR-002-cloud-native-deployment.md).

## Estado actual

Las ocho User Stories están implementadas. Cada microservicio expone `GET /health`, usa su propia base de datos SQLite y comunica por REST/JSON. El frontend es un cliente con vistas de operador y conductor. Docker Compose orquesta los tres contenedores en una red interna.

## Componentes

| Componente | Tipo | Responsabilidad | Base de datos | Historias |
|---|---|---|---|---|
| `sites` | Microservicio FastAPI | Sitios, `maxPowerKw` y cargadores; consultas REST para Charging | `sites.db` | US-01, US-02 |
| `charging` | Microservicio FastAPI | Vehículos, solicitudes, horarios, sesiones y resúmenes | `charging.db` | US-03 – US-08 |
| `frontend` | Cliente Streamlit | Interfaz para operador y conductor; no posee datos | Ninguna | US-01 – US-08 (vistas) |

El frontend **no es un microservicio**: no añade endpoints ni abre las bases de datos. Solo llama a las API por `httpx`, con el cliente centralizado en `services/frontend/src/api.py`.

## Comunicación entre servicios

- `charging` consulta a `sites` con `GET /sites/{siteId}` (existencia y `maxPowerKw`) y `GET /sites/{siteId}/chargers` (cargadores disponibles).
- La URL base se lee de `SITES_SERVICE_URL`: `http://sites:8001` en Compose, `http://localhost:8001` en ejecución local.
- Timeout de 2 segundos. Si Sites falla, Charging devuelve `503 SITES_UNAVAILABLE` y no modifica datos. No hay reintentos, caché ni circuit breaker.
- El frontend conoce las dos URLs base (`SITES_SERVICE_URL`, `CHARGING_SERVICE_URL`) y no hay API Gateway.

## Estructura de archivos

```text
services/
├── __init__.py
├── sites/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/{__init__.py, config.py, db.py, main.py, models.py}
│   └── tests/{__init__.py, test_health.py, ...}
├── charging/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/{__init__.py, config.py, db.py, main.py, models.py, scheduler.py, sites_client.py}
│   └── tests/{__init__.py, test_health.py, ...}
└── frontend/
    ├── Dockerfile
    ├── README.md
    ├── requirements.txt
    ├── src/{__init__.py, api.py, app.py}
    └── tests/{__init__.py, test_api.py, test_entrypoint.py, test_ui.py}
```

`config.py` lee variables de entorno; `db.py` crea las tablas SQLite; `main.py` define la app FastAPI; `scheduler.py` aplica el límite de potencia; `sites_client.py` hace las llamadas a Sites; `api.py` y `app.py` son el cliente y la interfaz Streamlit.

## Puertos y persistencia

| Componente | Puerto host | Volumen | Fichero |
|---|---|---|---|
| `sites` | 8001 | `sites-data` | `/data/sites.db` |
| `charging` | 8002 | `charging-data` | `/data/charging.db` |
| `frontend` | 8501 | — | — |

Los volúmenes nombrados hacen que los datos sobrevivan a la recreación de contenedores. Ningún servicio abre la base de datos del otro.

## Variables de entorno

Los valores por defecto están en [`.env.example`](../.env.example) y permiten ejecutar sin crear `.env`.

| Variable | Componente | Valor por defecto en Compose |
|---|---|---|
| `SITES_HOST` / `SITES_PORT` | `sites` | `0.0.0.0` / `8001` |
| `CHARGING_HOST` / `CHARGING_PORT` | `charging` | `0.0.0.0` / `8002` |
| `SITES_DATABASE_PATH` | `sites` | `/data/sites.db` |
| `CHARGING_DATABASE_PATH` | `charging` | `/data/charging.db` |
| `SITES_SERVICE_URL` | `charging`, `frontend` | `http://sites:8001` |
| `CHARGING_SERVICE_URL` | `frontend` | `http://charging:8002` |
| `FRONTEND_PORT` | `frontend` | `8501` |
| `SITES_HOST_PORT` / `CHARGING_HOST_PORT` / `FRONTEND_HOST_PORT` | publicación en host | `8001` / `8002` / `8501` |

No hay credenciales ni secretos: todo se configura por entorno y `.env` está ignorado por Git.

## Ejecución

Con Docker Compose desde la raíz del repositorio:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Sin Compose, en un entorno virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -r services/sites/requirements.txt -r services/charging/requirements.txt -r services/frontend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn services.sites.src.main:app --host 0.0.0.0 --port 8001
.\.venv\Scripts\python.exe -m uvicorn services.charging.src.main:app --host 0.0.0.0 --port 8002
```

Y en otra terminal, para el frontend:

```powershell
$env:SITES_SERVICE_URL = "http://localhost:8001"
$env:CHARGING_SERVICE_URL = "http://localhost:8002"
.\.venv\Scripts\python.exe -m streamlit run services/frontend/src/app.py --server.port 8501
```

Swagger/OpenAPI: http://localhost:8001/docs y http://localhost:8002/docs. Frontend: http://localhost:8501.

Validaciones:

```powershell
python -m pytest -q
python -m ruff check .
```

## Dependencias

| Archivo | Contenido principal |
|---|---|
| `services/sites/requirements.txt` | `fastapi`, `uvicorn`, `pydantic` (versiones fijadas) |
| `services/charging/requirements.txt` | `fastapi`, `uvicorn`, `pydantic`, `httpx` |
| `services/frontend/requirements.txt` | `httpx`, `streamlit` |
| `requirements-dev.txt` (raíz) | `pytest`, `ruff`, `httpx` |

Python 3.11. SQLite se usa desde la biblioteca estándar. No se han añadido dependencias para el frontend.
