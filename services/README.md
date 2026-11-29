# Servicios

Aquí vive cada servicio del MVP. En Hito 1 hay **exactamente dos** servicios backend independientes. La arquitectura completa está en [docs/architecture/architecture.md](../docs/architecture/architecture.md) y la decisión de stack en [ADR-001](../docs/architecture/ADR-001-technology-stack.md).

## Servicios del MVP

| Servicio | Responsabilidad | Base de datos | Historias |
| --- | --- | --- | --- |
| `sites` | Sitios, potencia máxima (`maxPowerKw`) y cargadores de cada sitio | `sites.db` | #1, #2 |
| `charging` | Vehículos, solicitudes, horarios, límite de potencia y monitorización | `charging.db` | #3 – #8 |

### Estructura prevista de cada servicio

```text
services/
├── sites/
│   ├── README.md   # responsabilidad, API y datos propios
│   ├── src/
│   └── tests/
└── charging/
    ├── README.md
    ├── src/
    └── tests/
```

Todavía no hay código: esto es solo la estructura acordada.

## Reglas del MVP

- Cada servicio es un proceso Uvicorn propio y escucha en su puerto.
- Cada servicio es dueño de su fichero SQLite; el otro servicio no lo abre.
- `charging` consulta a `sites` por REST/JSON con `httpx` para obtener sitios, cargadores y `maxPowerKw`.
- No hay Docker obligatorio: se usa un entorno virtual y dos procesos Uvicorn.
- No se guardan secretos en el repositorio: se usan variables de entorno y un `.env.example` cuando haga falta.
- No hay API Gateway, bus de eventos, Redis ni Kubernetes.

## Ideas futuras (fuera del MVP)

Estas ideas no están implementadas ni planificadas para Hito 1. Si se abordan en otra fase, se documentarán primero en una nueva ADR y en sus historias:

- Servicio de identidad y autenticación real.
- Facturación y pagos.
- Notificaciones y telemetría.
- Integración con cargadores reales (OCPP).
- API Gateway, bus de eventos o despliegue en contenedores.
