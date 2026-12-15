# VoltShare

**Plataforma para la gestión compartida de recarga de vehículos eléctricos.**

Este README recoge la definición del proyecto para el Hito 1: problema, modelo de negocio, arquitectura de referencia, contratos REST y encuadre NIST. El desarrollo del código se plantea en los hitos siguientes.

## Índice

- [Problema y enfoque](#problema-y-enfoque)
- [Modelo de negocio](#modelo-de-negocio)
- [Arquitectura](#arquitectura)
- [API REST](#api-rest)
- [NIST](#nist)
- [Gestión del proyecto en GitHub](#gestión-del-proyecto-en-github)
- [Estructura de la entrega](#estructura-de-la-entrega)
- [Limitaciones](#limitaciones)
- [Contribución](#contribución)

## Problema y enfoque

La recarga de un vehículo eléctrico depende de un recurso limitado: la potencia disponible en un sitio. Si varios conductores solicitan sesiones al mismo tiempo, hace falta repartir esa capacidad sin superar el límite del sitio.

VoltShare plantea una plataforma sencilla con dos roles:

- **Operador de sitio:** crea sitios, fija la potencia máxima (`maxPowerKw`), registra cargadores, genera horarios y consulta el uso.
- **Conductor:** registra su vehículo, solicita una sesión y consulta o cancela sus reservas.

La idea es demostrar, con datos simulados, cómo una regla de asignación determinista respeta el límite de potencia. No se busca construir una plataforma de producción.

## Modelo de negocio

El modelo objetivo es una plataforma multi-sided: conecta conductores, propietarios de sitios y operadores. El valor aumenta al compartir cargadores y al evitar que cada operador desarrolle su propio sistema.

| Bloque | VoltShare |
| --- | --- |
| Segmentos de clientes | Conductores particulares y flotas; propietarios de sitios de recarga; operadores de movilidad eléctrica. |
| Propuestas de valor | Disponibilidad clara de los puntos de recarga, una sola interfaz para varios sitios y uso compartido de la potencia. |
| Canales | Aplicación web y API REST para clientes externos. |
| Relación con clientes | Registro simulado de conductores y consulta libre de las sesiones. Sin soporte ni SLAs reales en el MVP. |
| Fuentes de ingresos (previstas) | Suscripción para operadores y comisión por sesión. No están implementadas. |
| Actividades clave | Gestión de sitios y cargadores, recepción de solicitudes, generación del horario y supervisión del uso. |
| Recursos clave | Las dos API, los datos de sitios y sesiones y el planificador de potencia. |
| Socios clave (previstos) | Fabricantes de cargadores y proveedores de energía. Sin integración real en el MVP. |
| Estructura de costes (prevista) | Infraestructura cloud, mantenimiento del software e integración con hardware. |

La parte económica es una hipótesis de negocio. En este hito solo se documenta; no hay facturación ni precios implementados.

## Arquitectura

La arquitectura se diseñó deliberadamente pequeña: dos servicios independientes con su propia base de datos y un cliente Streamlit que consume ambos servicios por REST.

```mermaid
flowchart TB
    Driver[Conductor] --> UI[Cliente Streamlit]
    Operator[Operador] --> UI
    UI -- "REST / JSON" --> Sites[Sites Service]
    UI -- "REST / JSON" --> Charging[Charging Service]
    Charging -- "REST / JSON" --> Sites
    Sites --> SitesDB[("sites.db")]
    Charging --> ChargingDB[("charging.db")]
```

| Componente | Responsabilidad | Datos propios |
| --- | --- | --- |
| `sites` | Sitios, potencia máxima y cargadores. | `sites.db` |
| `charging` | Vehículos, solicitudes, horarios, sesiones y resumen de uso. | `charging.db` |
| Cliente Streamlit | Formularios para operador y conductor. No posee datos. | Ninguno |

`charging` consulta a `sites` para comprobar que un sitio existe, obtener `maxPowerKw` y leer los cargadores disponibles. No replica esos datos: los pide por REST cuando los necesita. La decisión de stack está en [ADR-001](docs/architecture/ADR-001-technology-stack.md) y el detalle de componentes y flujos en [architecture.md](docs/architecture/architecture.md).

Quedan fuera de alcance: API Gateway, bus de eventos, Redis, Kubernetes, autenticación real, OCPP, pagos y notificaciones.

## API REST

Los contratos se definieron antes del código. Los endpoints principales son:

- `sites`: crear/listar sitios, consultar un sitio, cambiar `maxPowerKw`, registrar/listar cargadores.
- `charging`: registrar/listar vehículos, crear/listar solicitudes, generar/consultar horarios, consultar/cancelar sesiones y consultar el resumen de un sitio.

Todos los campos usan camelCase (`maxPowerKw`, `siteId`, `startTime`, `durationMin`, `batteryCapacityKwh`). El sobre de error previsto usa `error.code`, `error.message` y `error.details`, con códigos como `VALIDATION_ERROR`, `NOT_FOUND`, `CONFLICT` y `SITES_UNAVAILABLE`.

La especificación completa está en [api-specification.md](docs/api/api-specification.md).

## NIST

El análisis usa las dos referencias exigidas:

- **SP 800-145:** las cinco características esenciales de cloud computing.
- **SP 500-292:** los cinco actores de la arquitectura de referencia.

La conclusión es que VoltShare tiene un diseño cloud-native objetivo, pero en este hito es solo un prototipo local con datos simulados. Las capacidades cloud se analizan como objetivo de diseño, no como funcionalidades ya desplegadas como servicio.

El trabajo completo está en [nist-analysis.md](docs/nist/nist-analysis.md).

## Gestión del proyecto en GitHub

El repositorio individual se configuró con:

- `.gitignore` adaptado al stack (entornos, state de Terraform, secretos y cachés).
- Estrategia de ramas a partir de `main` e integración mediante Pull Request.
- Convención de commits semánticos (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
- Plantillas para historias de usuario y Pull Requests en `.github/`.
- Backlog de ocho historias de usuario, organizado por milestones y vinculado al tablero de GitHub Projects.

Las reglas de trabajo están en [CONTRIBUTING.md](CONTRIBUTING.md).

## Estructura de la entrega

```text
entregas/Hito-1/
├── .github/ISSUE_TEMPLATE/user_story.md
├── .github/PULL_REQUEST_TEMPLATE.md
├── .gitignore
├── CONTRIBUTING.md
├── README.md
└── docs/
    ├── api/
    │   ├── README.md
    │   └── api-specification.md
    ├── architecture/
    │   ├── README.md
    │   ├── ADR-001-technology-stack.md
    │   └── architecture.md
    └── nist/
        └── nist-analysis.md
```

## Limitaciones

- Los datos son simulados: no hay vehículos reales ni integración con cargadores físicos.
- No hay autenticación, pagos ni facturación.
- La arquitectura está preparada para crecer, pero en este hito solo se documenta.

## Contribución

Las normas de ramas, commits, issues y Pull Requests están en [CONTRIBUTING.md](CONTRIBUTING.md).
