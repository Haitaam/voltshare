# Arquitectura inicial de VoltShare (MVP)

- **Estado:** definida para el Hito 1
- **Relacionado:** [ADR-001](ADR-001-technology-stack.md), issues [#1](https://github.com/Haitaam/voltshare/issues/1) a [#8](https://github.com/Haitaam/voltshare/issues/8)

## 1. Objetivo y alcance

Esta arquitectura describe el MVP de VoltShare: dos servicios backend independientes, datos simulados y ejecución local en el portátil del estudiante. No es una plataforma de producción.

Está fuera del MVP: API Gateway, bus de eventos, Redis, Kubernetes, service mesh, autenticación real, integración con hardware (OCPP), facturación y notificaciones. Si se necesitan más adelante, se decidirán en una nueva ADR.

| Servicio | Historias que cubre |
| --- | --- |
| `sites` | #1 crear sitio con límite de potencia, #2 registrar cargadores |
| `charging` | #3 vehículos, #4 solicitudes, #5 horario, #6 límite de potencia, #7 y #8 monitorización |

## 2. Componentes principales

| Componente | Tipo | Responsabilidad principal |
| --- | --- | --- |
| EV Driver | Actor | Registra su vehículo, solicita una sesión, consulta y cancela sus sesiones. |
| Site Operator | Actor | Crea sitios, configura la potencia máxima, registra cargadores, genera horarios y supervisa el uso. |
| Interfaz Streamlit | Cliente, no microservicio | Formularios sencillos para ambos roles. Llama a los servicios por REST. No posee las bases de datos SQLite. |
| Sites Service | FastAPI + Uvicorn | Dueño de sitios, potencia máxima y cargadores. |
| Charging Service | FastAPI + Uvicorn | Dueño de vehículos, solicitudes, horarios y sesiones. |
| `sites.db` | SQLite | Persistencia exclusiva de Sites Service. |
| `charging.db` | SQLite | Persistencia exclusiva de Charging Service. |

Los actores también pueden llamar a las APIs directamente (con `curl` o `httpx`). Streamlit es la interfaz prevista: no sería un microservicio ni tendría datos propios. Cada servicio mantiene su SQLite, como se detalla en la sección 5.

## 3. Diagrama de la arquitectura

```mermaid
flowchart TB
    Driver[EV Driver]
    Operator[Site Operator]

    subgraph Clients["Interfaz de usuario"]
        UI[Interfaz Streamlit · cliente]
    end

    subgraph Services["Servicios FastAPI — procesos Uvicorn independientes"]
        Sites[Sites Service · FastAPI]
        Charging[Charging Service · FastAPI]
    end

    subgraph Storage["Persistencia — SQLite, un fichero por servicio"]
        SitesDB[("sites.db")]
        ChargingDB[("charging.db")]
    end

    Driver --> UI
    Operator --> UI
    UI -- "REST / JSON sobre HTTP" --> Sites
    UI -- "REST / JSON sobre HTTP" --> Charging
    Charging -- "REST / JSON sobre HTTP<br/>consulta sitios y cargadores" --> Sites
    Sites --> SitesDB
    Charging --> ChargingDB
```

Cada servicio corre en su propio proceso y puerto. No hay un componente delante de ellos que enrute las peticiones: el cliente conoce las dos URLs base.

## 4. Responsabilidades y límites

### Sites Service

- Crear, listar y actualizar sitios con nombre, ubicación y potencia máxima `maxPowerKw` (US-01, validación `> 0`).
- Registrar y listar cargadores de un sitio, con potencia nominal y estado simulado (US-02).
- Exponer consultas REST de sitios y cargadores para que Charging Service las use al planificar.
- **No** genera horarios, **no** guarda vehículos ni solicitudes.

### Charging Service

- Registrar vehículos con matrícula única y conductor simulado (US-03).
- Recibir solicitudes de recarga en estado pendiente (US-04).
- Generar el horario con una regla de prioridad simple y determinista: ordenar por hora de inicio (US-05).
- Aplicar el límite de potencia del sitio usando los datos obtenidos de Sites Service (US-06).
- Permitir consultar y cancelar sesiones, y ofrecer el resumen del sitio (US-07, US-08).
- **No** crea ni modifica sitios ni cargadores.

La frontera es clara: si un dato describe la infraestructura, pertenece a `sites`; si describe la demanda o el uso, pertenece a `charging`.

## 5. Propiedad de los datos

| Dato | Dueño | Observaciones |
| --- | --- | --- |
| `Site` (id, name, location, maxPowerKw) | Sites Service — `sites.db` | `maxPowerKw` solo se cambia aquí. |
| `Charger` (id, siteId, nominalPowerKw, status) | Sites Service — `sites.db` | Estado simulado, sin telemetría real. |
| `Vehicle` (plate, model, batteryCapacityKwh, driverId) | Charging Service — `charging.db` | Matrícula única. |
| `ChargingRequest` (vehicleId, siteId, startTime, durationMin, status) | Charging Service — `charging.db` | `siteId` es una referencia, no una copia. |
| Asignaciones del horario (chargerId, franja, potencia) | Charging Service — `charging.db` | `chargerId` es una referencia. |
| `Session` (estado, cancelación) | Charging Service — `charging.db` | Estado simulado. |

Reglas para evitar duplicidad:

- Cada dato tiene un único dueño. No hay dos ficheros con la misma tabla.
- Charging guarda identificadores (`siteId`, `chargerId`), pero **no** replica `maxPowerKw` ni los atributos del cargador.
- Para planificar, Charging pide esos valores a Sites por REST. Así el límite usado siempre es el vigente (US-06).
- Ningún servicio abre la base de datos del otro.

## 6. Comunicación entre servicios

- Protocolo: HTTP con cuerpos JSON. Cliente: `httpx` dentro de Charging Service.
- La URL base de Sites se configura con una variable de entorno (por ejemplo `SITES_SERVICE_URL`), sin valores secretos en el repositorio.
- Contrato acordado y detallado en [`docs/api/api-specification.md`](../api/api-specification.md):

| Método | Ruta | Uso |
| --- | --- | --- |
| `GET` | `/sites/{siteId}` | Obtener `maxPowerKw` y comprobar que el sitio existe. |
| `GET` | `/sites/{siteId}/chargers` | Obtener los cargadores disponibles del sitio. |

- No hay autenticación entre servicios: todo se ejecuta en `localhost` durante el MVP.
- Si Sites no responde, Charging devuelve un error claro y **no** genera un horario. No se añaden reintentos complejos ni circuit breakers.
- No se guarda una caché de los datos de Sites: se consultan en cada generación de horario. Es suficiente para dos servicios y evita estados desactualizados.

## 7. Flujos principales

### 7.1 Un conductor envía una solicitud (US-04)

1. El conductor registra su vehículo si aún no existe (US-03).
2. Envía una solicitud con `vehicleId`, `siteId`, `startTime` y `durationMin` a Charging Service.
3. Charging valida que el vehículo existe en `charging.db` y comprueba con `GET /sites/{siteId}` que el sitio existe.
4. Guarda la solicitud en `charging.db` con estado `pendiente` y devuelve su identificador.
5. La solicitud todavía no consume potencia: solo registra la intención.

### 7.2 Un operador genera un horario (US-05, US-06, US-08)

1. El operador pide a Charging Service que genere el horario de un sitio.
2. Charging consulta por REST a Sites Service los cargadores y el `maxPowerKw` del sitio.
3. Lee de `charging.db` las solicitudes pendientes de ese sitio.
4. Las ordena por hora de inicio y calcula la potencia por franja horaria, asignando cargadores mientras se cumpla `suma <= maxPowerKw`.
5. Guarda las asignaciones y actualiza cada solicitud: `programada` o `no programada` con el motivo.
6. El operador ve el resultado en el resumen del sitio (US-08) y el conductor ve sus sesiones programadas (US-07).

Si una sesión programada se cancela (US-07), Charging marca la sesión y su solicitud como `cancelada`; el resumen del sitio excluye esas asignaciones al calcular la potencia libre. Sites Service no participa en ese cambio porque no es dueño de las sesiones.

## 8. Atributos de calidad

- **Modularidad:** dos servicios con responsabilidades y bases de datos separadas; se pueden cambiar sin afectar al otro más allá del contrato REST.
- **Mantenibilidad:** aplicaciones pequeñas, validación con Pydantic, documentación OpenAPI generada por FastAPI y pruebas con pytest/TestClient.
- **Escalabilidad:** al ser procesos independientes, se pueden ejecutar en puertos distintos o migrar a otras máquinas más adelante. SQLite limita el escalado real; se acepta en el MVP.
- **Fiabilidad:** si Sites falla, Charging debe devolver un error claro y no generar un horario. Se prevé probar también el caso en que la suma supere `maxPowerKw`.
- **Seguridad:** secretos fuera del repositorio (`.env` ignorado), URLs configuradas por variables de entorno y escucha en local. No hay autenticación real porque US-03 usa un conductor simulado.

## 9. Relación con el stack elegido

La arquitectura sigue la [ADR-001](ADR-001-technology-stack.md): Python 3.11, FastAPI con Uvicorn, SQLite por servicio, `httpx` para REST y pytest para pruebas. Streamlit se plantea como cliente, sin añadir microservicios ni bases de datos externas.
