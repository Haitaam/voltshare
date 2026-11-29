# VoltShare

**Cloud-Native Platform for Intelligent Shared EV Charging Management**

VoltShare coordinates shared electric-vehicle charging between drivers, charging-site owners and operators. It makes chargers discoverable and bookable, allocates capacity intelligently, and handles the full session from reservation to billing — across providers, through a single cloud-native platform.

> **Estado actual:** Hito 1 — definición del proyecto, modelo de negocio, arquitectura y estructura del repositorio. Stack tecnológico definido en [ADR-001](docs/architecture/ADR-001-technology-stack.md); todavía no hay código de aplicación.

---

## Contents

- [Problem & approach](#problem--approach)
- [Business Model](#business-model)
- [Architecture](#architecture)
- [Stack tecnológico](#stack-tecnológico)
- [API REST](#api-rest)
- [NIST (SP 800-145 y SP 500-292)](#nist-alignment)
- [Repository structure](#repository-structure)
- [Milestones](#milestones)
- [Getting started](#getting-started)
- [Contributing](#contributing)
- [License](#license)

---

## Problem & approach

EV charging capacity is fragmented: chargers are owned by many different actors, availability changes in real time, and drivers have no reliable way to find and reserve a charger that will actually be free and fairly priced.

VoltShare treats charging as a **shared, orchestrated resource**:

- **Drivers** discover, reserve and start charging sessions, with transparent pricing.
- **Site owners** expose their chargers, control access and monetise idle capacity.
- **Operators / fleets** manage many sites and users through one interface and APIs.
- **The platform** applies intelligent scheduling so that demand matches available capacity and grid constraints.

## Business Model

The model is a **multi-sided platform**: value grows with the number of drivers and chargers connected.

| Canvas block | VoltShare |
| --- | --- |
| **Customer segments** | EV drivers (private and fleet), residential / workplace / retail site owners, charging network operators, municipalities |
| **Value propositions** | For drivers: guaranteed availability, one account across providers, transparent dynamic pricing. For owners: monetise idle chargers, remote control and usage data. For operators: unified management, load balancing, lower support cost |
| **Channels** | Web and mobile app, partner portals, public API for third-party integrations |
| **Customer relationships** | Self-service onboarding, ratings and trust signals, SLAs for professional partners |
| **Revenue streams** | Commission per charging session, subscription for operators and fleets, premium features and data/insight services |
| **Key activities** | Service orchestration, smart scheduling, identity and payments, charger integration, monitoring |
| **Key resources** | Platform and APIs, availability/pricing/usage data, integration layer (e.g. OCPP), brand and partner network |
| **Key partners** | Charger manufacturers, energy suppliers, payment providers, cloud provider, public authorities |
| **Cost structure** | Cloud infrastructure, payment fees, integrations and certification, support, engineering |

El Canvas describe el modelo de negocio objetivo. El MVP de Hito 1 cubre solo la gestión de sitios, cargadores, vehículos, solicitudes, horarios y monitorización (US-01 a US-08); pagos, identidad real e integración con hardware quedan fuera de este alcance.

## Architecture

La arquitectura acordada para el MVP es deliberadamente pequeña: **dos servicios FastAPI independientes**, cada uno con su propia base de datos SQLite, que se comunican por **REST/JSON sobre HTTP**. No hay API Gateway, bus de eventos, Redis ni Kubernetes en Hito 1.

```mermaid
flowchart TB
    Driver[EV Driver] --> UI[Interfaz Streamlit opcional]
    Operator[Site Operator] --> UI
    UI -- "REST / JSON" --> Sites[Sites Service · FastAPI]
    UI -- "REST / JSON" --> Charging[Charging Service · FastAPI]
    Charging -- "REST / JSON: sitios y cargadores" --> Sites
    Sites --> SitesDB[("sites.db")]
    Charging --> ChargingDB[("charging.db")]
```

- **`sites`**: sitios, potencia máxima (`maxPowerKw`) y cargadores (US-01, US-02).
- **`charging`**: vehículos, solicitudes, horarios, límite de potencia y monitorización (US-03 – US-08).

La descripción completa de responsabilidades, propiedad de datos, flujos y atributos de calidad está en [`docs/architecture/architecture.md`](docs/architecture/architecture.md). La decisión del stack se registró en [ADR-001](docs/architecture/ADR-001-technology-stack.md).

### Quality attributes

- **Modularidad** — dos servicios con responsabilidades y datos separados.
- **Mantenibilidad** — aplicaciones pequeñas, validación con Pydantic, OpenAPI automática y pruebas con pytest.
- **Escalabilidad** — procesos independientes en puertos distintos; SQLite limita el escalado real (aceptado en el MVP).
- **Fiabilidad** — si `sites` falla, `charging` devuelve un error claro en lugar de generar un horario incorrecto.
- **Seguridad** — secretos fuera del repositorio mediante variables de entorno; sin autenticación real porque el conductor es simulado.

## Stack tecnológico

Decidido en [ADR-001](docs/architecture/ADR-001-technology-stack.md). Dos componentes independientes, sin infraestructura pesada:

| Capa | Elección |
| --- | --- |
| Backend | Python 3.11 + FastAPI (Uvicorn) |
| Persistencia | SQLite, un fichero `.db` por servicio |
| Comunicación | REST/JSON entre servicios con `httpx` |
| Pruebas | `pytest` + `TestClient` de FastAPI |
| Frontend | Streamlit, opcional para la demo |
| Desarrollo local | `venv`, dos procesos Uvicorn y variables de entorno |

`sites` gestiona sitios y cargadores; `charging` gestiona vehículos, solicitudes, horarios y sesiones, y consulta a `sites` por REST para obtener el límite de potencia. No hay broker de eventos ni Kubernetes: el detalle del MVP está en [architecture.md](docs/architecture/architecture.md).

## API REST

Los contratos previstos para el MVP están en [`docs/api/api-specification.md`](docs/api/api-specification.md): endpoints de `sites` (sitios, potencia y cargadores), endpoints de `charging` (vehículos, solicitudes, horarios y sesiones), formatos JSON en camelCase, códigos de respuesta y la llamada interna de `charging` a `sites`. Son contratos planificados: todavía no hay endpoints implementados.

## NIST alignment

El análisis completo está en [`docs/nist/nist-analysis.md`](docs/nist/nist-analysis.md). Se basa en **NIST SP 800-145** (las cinco características esenciales de cloud computing) y **NIST SP 500-292** (los cinco actores de la arquitectura de referencia), que son las referencias exigidas en el Hito 1.

El documento distingue el diseño cloud-native objetivo del prototipo local actual: las capacidades cloud se analizan como planificadas o futuras, no como implementadas. Los actores no representados en VoltShare (broker, auditor y carrier) se indican como tales. NIST CSF 2.0 se menciona solo como contexto complementario opcional, no como sustituto de SP 800-145 ni de SP 500-292.

## Repository structure

```text
voltshare/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   └── user_story.md         # User story template
│   └── PULL_REQUEST_TEMPLATE.md  # PR checklist
├── docs/
│   ├── architecture/             # Architecture decisions and diagrams
│   ├── api/                      # API contracts
│   └── nist/                     # NIST SP 800-145 y SP 500-292
├── services/                     # Microservices (one folder each)
├── CONTRIBUTING.md               # Branch strategy and commit conventions
├── README.md                     # This file
└── .gitignore                    # Temporary and sensitive files
```

## Milestones

| Milestone | Goal | Status |
| --- | --- | --- |
| Hito 1 | Project definition, business model, architecture and repository structure | Completado (documentación) |
| Hito 2 | Stack selection, service boundaries, API and architecture documentation | Completado (documentación incluida en Hito 1) |
| Hito 3 | Implementation of the first vertical slice | Planificado (backlog #1–#8) |

Los tres hitos están creados como milestones de GitHub y las historias #1 a #8 están asignadas a Hito 3. El seguimiento se hace en el [tablero de GitHub Projects](https://github.com/users/Haitaam/projects/3), con una vista por hito. Las fechas y el alcance de la implementación quedan por confirmar con las instrucciones de la asignatura.

## Getting started

```bash
git clone https://github.com/Haitaam/voltshare.git
cd voltshare
```

There is nothing to run yet: this milestone only creates the structure and documentation. Never commit credentials — use `.env` files locally (ignored) and provide a `.env.example` when a service needs configuration.

## Contributing

1. Create a feature branch from `main` and follow the conventions in [CONTRIBUTING.md](CONTRIBUTING.md).
2. Open an issue with the **User Story** template and reference it from your PR with `Closes #N`.
3. Use semantic commit messages and fill in the **Pull Request** template before requesting a review.

## License

To be decided.
