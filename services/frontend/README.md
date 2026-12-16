# Frontend de VoltShare (Streamlit)

Interfaz de usuario del MVP. Es un **cliente** de los servicios `sites` y `charging`: no posee datos y no implementa reglas de negocio. La planificación de horarios, el límite de potencia y las validaciones de negocio siguen siendo responsabilidad de los backends.

## Estructura

```text
services/frontend/
├── src/
│   ├── api.py    # cliente HTTP centralizado (GET/POST/PATCH/DELETE)
│   └── app.py    # entrypoint de Streamlit y vistas
├── tests/
│   ├── test_api.py
│   ├── test_entrypoint.py
│   └── test_ui.py
├── Dockerfile
└── requirements.txt
```

## Ejecución local

```powershell
$env:SITES_SERVICE_URL = "http://localhost:8001"
$env:CHARGING_SERVICE_URL = "http://localhost:8002"
python -m streamlit run services/frontend/src/app.py --server.port 8501
```

Dentro de Docker Compose los valores por defecto apuntan a `http://sites:8001` y `http://charging:8002`. No hay secretos ni credenciales en el frontend.

## Funcionalidades

| Rol | Funcionalidad | User Story |
|---|---|---|
| Operador | Listar, crear sitios y cambiar `maxPowerKw` | US-01 |
| Operador | Listar y registrar cargadores | US-02 |
| Operador | Generar y consultar horarios | US-05 |
| Operador | Ver la capacidad del sitio | US-06 |
| Operador | Consultar resumen de uso | US-08 |
| Conductor | Registrar y consultar vehículos | US-03 |
| Conductor | Crear y consultar solicitudes de recarga | US-04 |
| Conductor | Consultar y cancelar sesiones programadas | US-07 |

## Cliente API

`src/api.py` centraliza todas las llamadas HTTP con timeout de 2 segundos. Devuelve `ApiResult` con `ok`, `data`, `error` y `status_code`; nunca expone excepciones internas. Los mensajes de error se toman del sobre `error.message` de la API o de un mensaje comprensible por código HTTP.

## Pruebas

```powershell
python -m pytest -q services/frontend/tests
python -m ruff check services/frontend
```

Las pruebas usan `httpx.MockTransport`: no necesitan servidores reales.
