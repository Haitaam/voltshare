# VoltShare

**Plataforma académica de gestión compartida de recarga de vehículos eléctricos (MVP).**

VoltShare resuelve un problema sencillo: la capacidad de recarga de un sitio es limitada y varias solicitudes pueden competir por ella. El proyecto demuestra, con datos simulados, cómo un operador configura sitios y cargadores y cómo un conductor solicita una sesión, respetando un límite de potencia `maxPowerKw`.

> **Estado real:** Hito 1 completado (documentación y arquitectura); Hito 2 implementado y validado con Docker Compose, pruebas en verde y builds de CI correctos; Hito 3 con código Terraform, 10 capturas generales de infraestructura, trazas del Reconciler Pattern y los 7 recursos de red aplicados y verificados. Siguen pendientes la salida original del `apply` inicial del experimento, las capturas específicas del drift y la evidencia de un `terraform destroy` correcto. No hay autenticación real, pagos, OCPP, cargadores físicos ni inteligencia artificial.

---

## Índice

- [Problema y enfoque](#problema-y-enfoque)
- [Arquitectura](#arquitectura)
- [Funcionalidades implementadas](#funcionalidades-implementadas)
- [Stack tecnológico](#stack-tecnológico)
- [Ejecución local](#ejecución-local)
- [API REST](#api-rest)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Estado del proyecto y limitaciones](#estado-del-proyecto-y-limitaciones)
- [NIST y proyecto](#nist-y-proyecto)
- [Contribuir](#contribuir)
- [Licencia](#licencia)

---

## Problema y enfoque

La capacidad de un punto de recarga compartido es finita. Sin una planificación sencilla, varias solicitudes podrían superar la potencia disponible del sitio. VoltShare modela esa capacidad como un recurso limitado:

- El **operador** crea sitios, fija `maxPowerKw`, registra cargadores, genera horarios y consulta el uso.
- El **conductor** registra su vehículo (simulado), envía solicitudes y consulta o cancela sus sesiones.
- El **planificador** ordena las solicitudes por hora de inicio y asigna cargadores sin superar el límite del sitio.

El modelo de negocio objetivo (plataforma multi-sided, suscripciones y comisiones) queda fuera del MVP; **ninguno de esos ingresos ni integraciones está implementado**.

## Arquitectura

Tres componentes, dos de ellos microservicios y uno cliente:

```mermaid
flowchart TB
    Driver[Conductor] --> UI[Frontend Streamlit]
    Operator[Operador] --> UI
    UI -- "REST / JSON" --> Sites[Sites Service · FastAPI]
    UI -- "REST / JSON" --> Charging[Charging Service · FastAPI]
    Charging -- "REST / JSON<br/>SITES_SERVICE_URL" --> Sites
    Sites --> SitesDB[("sites.db")]
    Charging --> ChargingDB[("charging.db")]
```

| Componente | Responsabilidad | Base de datos |
|---|---|---|
| `services/sites` | Dueño de sitios (`maxPowerKw`) y cargadores; expone consultas REST para Charging. | `sites.db` |
| `services/charging` | Dueño de vehículos, solicitudes, horarios, sesiones y resúmenes; consulta a Sites por REST. | `charging.db` |
| `services/frontend` | Cliente Streamlit para operador y conductor. No posee datos ni añade endpoints. | Ninguna |

No hay API Gateway, bus de eventos, Redis ni Kubernetes. Cada microservicio es dueño exclusivo de su SQLite. La comunicación entre contenedores usa los nombres de servicio de Compose (`http://sites:8001`).

La descripción detallada está en [`docs/architecture/architecture.md`](docs/architecture/architecture.md), la decisión del stack en [ADR-001](docs/architecture/ADR-001-technology-stack.md) y el empaquetado en [ADR-002](docs/architecture/ADR-002-cloud-native-deployment.md). El trabajo de infraestructura del Hito 3 se documenta en [`entregas/Hito-3/infra/README.md`](entregas/Hito-3/infra/README.md); no existe un directorio `infra/` en la raíz del repositorio.

## Funcionalidades implementadas

| US | Funcionalidad | Servicio / interfaz |
|---|---|---|
| US-01 | Crear y listar sitios; actualizar `maxPowerKw` | Sites + pestaña Operador |
| US-02 | Registrar y listar cargadores de un sitio | Sites + pestaña Operador |
| US-03 | Registrar y consultar vehículos (`driverId` simulado) | Charging + pestaña Conductor |
| US-04 | Crear y consultar solicitudes de recarga | Charging + pestaña Conductor |
| US-05 | Generar y consultar el horario de un sitio | Charging + pestaña Operador |
| US-06 | Respetar el límite de potencia del sitio | Planificador de Charging |
| US-07 | Consultar y cancelar sesiones programadas | Charging + pestaña Conductor |
| US-08 | Consultar resumen de potencia usada/libre y cargadores ocupados | Charging + pestaña Operador |

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.11 |
| Backend | FastAPI + Uvicorn, Pydantic para validación |
| Persistencia | SQLite (un fichero por servicio, en volúmenes de Compose) |
| Comunicación | REST/JSON sobre HTTP con `httpx` |
| Frontend | Streamlit + `httpx` |
| Pruebas y estilo | `pytest`, `ruff` |
| Entorno local | Docker y Docker Compose |
| CI | GitHub Actions: Ruff, Hadolint, pytest, build y publicación en GHCR desde `push` a `main` (tres imágenes publicadas correctamente tras la fusión del PR #9) |
| Infraestructura (Hito 3) | Terraform con backend remoto `azurerm` en Azure Blob Storage |

## Ejecución local

```powershell
git clone https://github.com/Haitaam/voltshare.git
cd voltshare
Copy-Item .env.example .env
docker compose up --build
```

También se puede ejecutar en segundo plano: `docker compose up --build -d`.

| Servicio | URL local | Swagger / OpenAPI |
|---|---|---|
| Sites | http://localhost:8001 | http://localhost:8001/docs |
| Charging | http://localhost:8002 | http://localhost:8002/docs |
| Frontend | http://localhost:8501 | — |

Los puertos y las URLs se configuran en [`.env.example`](.env.example). Los valores por defecto funcionan sin crear `.env`; dentro de Compose, `SITES_SERVICE_URL=http://sites:8001` y `CHARGING_SERVICE_URL=http://charging:8002`. Fuera de Compose, en un entorno virtual, se usan `http://localhost:8001` y `http://localhost:8002`.

No hay credenciales ni secretos en el repositorio: `.env`, `*.tfvars`, `*.tfstate` y claves están ignorados por Git.

Validaciones locales:

```powershell
python -m pytest -q
python -m ruff check .
```

## API REST

Los contratos implementados, con métodos, rutas, cuerpos, respuestas y errores, están en [`docs/api/api-specification.md`](docs/api/api-specification.md). FastAPI genera documentación OpenAPI automática en `/docs` de cada servicio.

La comunicación Charging → Sites usa `GET /sites/{siteId}` y `GET /sites/{siteId}/chargers`, con timeout de 2 segundos y error `503 SITES_UNAVAILABLE` si Sites no responde.

## Estructura del repositorio

```text
voltshare/
├── .github/workflows/ci.yml
├── docs/                       # arquitectura, ADR, API, NIST y evidencias
├── entregas/                   # entregas Hito-1, Hito-2 y Hito-3 y sus ZIPs
│   ├── Hito-1/                 # documentación y arquitectura
│   ├── Hito-2/                 # aplicación, Docker Compose, CI y evidencia
│   ├── Hito-3/                 # Terraform y evidencia del Reconciler Pattern
│   │   └── infra/              # bootstrap, red, cómputo y persistencia
│   ├── VoltShare-Hito-1.zip
│   ├── VoltShare-Hito-2.zip
│   └── VoltShare-Hito-3.zip
├── services/
│   ├── sites/                  # FastAPI: sitios y cargadores
│   ├── charging/               # FastAPI: vehículos, solicitudes, horarios, sesiones
│   └── frontend/               # Streamlit: operador y conductor
├── compose.yaml
├── .env.example
├── CONTRIBUTING.md
└── README.md
```

## Estado del proyecto y limitaciones

- **Hito 1 — completado:** documentación del problema, arquitectura, contratos REST y análisis NIST.
- **Hito 2 — completado y validado:** MVP de las ocho User Stories en FastAPI y Streamlit con SQLite, orquestado con Docker Compose. Las 155 pruebas pasan, Ruff y Hadolint no reportan incidencias y los builds de CI son correctos. La publicación en GHCR se ejecutó correctamente tras la fusión del PR #9 en `main` (imágenes `sites`, `charging` y `frontend`).
- **Hito 3 - trabajo existente con evidencia pendiente:** código Terraform modular en `entregas/Hito-3/infra/` (bootstrap, red, cómputo y persistencia), backend remoto con bloqueo de estado, 10 capturas generales de Azure, trazas del Reconciler Pattern y evidencia del `apply` de los 7 recursos de red, que ya están creados y verificados. Siguen pendientes la salida original del `apply` inicial del experimento, las capturas específicas del drift y la evidencia de un `terraform destroy` correcto.
- **Hito 4 — implementado localmente, pendiente de validación externa:** CD tras CI en `main`, auditoría Reconciler con `terraform plan -detailed-exitcode`, despliegue desde GHCR por tag SHA y rollback. Requiere GitHub Secrets, OIDC/RBAC y un runner dentro de la VNet. La aplicación **no** está desplegada en Azure.
- **Persistencia:** SQLite en volúmenes `sites-data` y `charging-data`. Sobrevive a recreación de contenedores, no a borrado de volúmenes.
- **Sin autenticación real:** `driverId` es un texto introducido por el usuario.
- **Sin pagos, facturación ni notificaciones.**
- **Sin hardware real ni OCPP:** cargadores y sesiones son simulados.
- **Sin IA:** la asignación es determinista por orden de hora de inicio y límite de potencia.
- **SQLite limita concurrencia y escalado:** diseño aceptado para una demo universitaria de un solo usuario.
- Los estados `enCurso` y `completada` están previstos en el contrato, pero los endpoints implementados solo producen `programada` y `cancelada`.

## Despliegue continuo (Hito 4)

El workflow [`cd.yml`](.github/workflows/cd.yml) se activa cuando CI termina con éxito en `main`, audita el State remoto con `terraform plan -detailed-exitcode` y solo entonces permite el despliegue desde GHCR mediante un runner privado. El override [`compose.deploy.yaml`](compose.deploy.yaml) consume imágenes por tag SHA y [`scripts/deploy-hito4.sh`](scripts/deploy-hito4.sh) realiza healthchecks y rollback.

La decisión técnica está en [ADR-003](docs/architecture/ADR-003-continuous-delivery.md), el procedimiento en [docs/deployment/README.md](docs/deployment/README.md) y las validaciones locales en [docs/evidence/hito4-cd-validation.md](docs/evidence/hito4-cd-validation.md). La residencia europea de los recursos y datos se documenta en [docs/evidence/hito4-rgpd.md](docs/evidence/hito4-rgpd.md).

**No se ha ejecutado ningún despliegue real**: faltan GitHub Secrets, configuración OIDC/RBAC y el registro del runner. No se ha abierto ninguna IP pública ni nuevo puerto.

## NIST y proyecto

El análisis frente a NIST SP 800-145 y SP 500-292 está en [`docs/nist/nist-analysis.md`](docs/nist/nist-analysis.md). Separa claramente las funciones del MVP ya implementadas de las capacidades cloud que siguen siendo objetivo de diseño.

## Contribuir

1. Crea una rama desde `main` siguiendo [`CONTRIBUTING.md`](CONTRIBUTING.md).
2. Abre una PR con el template y referencia el issue (`Closes #N`).
3. Usa mensajes de commit semánticos.

## Licencia

Por decidir.
