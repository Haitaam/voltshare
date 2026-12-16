# Especificación de la API REST del MVP

- **Estado:** contratos **implementados** en los dos microservicios y consumidos por el frontend Streamlit.
- **Relacionado:** [arquitectura](../architecture/architecture.md), [ADR-001](../architecture/ADR-001-technology-stack.md), [servicios](../../services/README.md), issues [#1](https://github.com/Haitaam/voltshare/issues/1) a [#8](https://github.com/Haitaam/voltshare/issues/8).

Este documento describe las interfaces HTTP reales de `sites` y `charging`. FastAPI genera además documentación OpenAPI automática en `/docs` de cada servicio (`http://localhost:8001/docs` y `http://localhost:8002/docs`). Los nombres de campos se mantienen en camelCase, tal como aparecen en los modelos Pydantic.

## 1. Convenciones generales

| Servicio | URL base local | Dueño de los datos |
| --- | --- | --- |
| Sites Service | `http://localhost:8001` | Sitios, potencia máxima y cargadores (`sites.db`) |
| Charging Service | `http://localhost:8002` | Vehículos, solicitudes, horarios y sesiones (`charging.db`) |

- Formato: JSON con codificación UTF-8. Todos los nombres de campo van en **camelCase**.
- Fechas y horas: cadena ISO 8601 con fecha y hora, por ejemplo `"2026-12-01T09:00:00"`. El backend la almacena como texto y el planificador la interpreta con `datetime.fromisoformat`; una hora no interpretable produce una solicitud `rechazada` con motivo `hora de inicio inválida`. El frontend valida el formato antes de enviarla.
- La potencia se expresa en kW como número decimal, por ejemplo `11.0`.
- No hay autenticación, tokens ni cabeceras especiales: todo se ejecuta en `localhost`.
- Los identificadores son enteros generados por el servicio que es dueño del dato.
- No hay API Gateway: el cliente (Streamlit, `curl` u `httpx`) conoce las dos URL base.

## 2. Formato de error y validación

Los errores de aplicación usan un sobre común:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "maxPowerKw debe ser mayor que 0",
    "details": [
      { "field": "maxPowerKw", "issue": "debe ser mayor que 0" }
    ]
  }
}
```

| `code` | Estado HTTP | Cuándo se usa |
| --- | --- | --- |
| `VALIDATION_ERROR` | `400` o `422` | Regla de negocio incumplida (`400`) o cuerpo con tipo/formato inválido (`422`). |
| `NOT_FOUND` | `404` | El recurso indicado no existe. |
| `CONFLICT` | `409` | Conflicto, por ejemplo una matrícula repetida. |
| `SITES_UNAVAILABLE` | `503` | Charging no puede contactar con Sites Service. |

Notas sobre la validación:

- `maxPowerKw` debe ser mayor que `0` (US-01) y la matrícula debe ser única (US-03). Son reglas de negocio: devuelven `400` o `409` con el sobre anterior.
- FastAPI/Pydantic devuelve `422` con el campo `detail` para errores de esquema; no se ha uniformizado al sobre común. El frontend muestra un mensaje genérico de datos no válidos cuando recibe esa forma.
- `details` puede omitirse cuando no hay campos concretos que señalar.

## 3. Endpoints de Sites Service

### S0. Health

- **Método y ruta:** `GET /health`
- **Respuesta `200`:** `{ "service": "sites", "status": "ok" }`
- Se usa con los healthchecks de Docker Compose y con el panel de estado del frontend.

### S1. Crear un sitio (US-01)

- **Método y ruta:** `POST /sites`
- **Descripción:** crea un sitio con nombre, ubicación y potencia máxima disponible.
- **Cuerpo de ejemplo:**

```json
{
  "name": "Sitio Centro",
  "location": "Av. Principal 12",
  "maxPowerKw": 22.0
}
```

- **Respuesta `201`:**

```json
{
  "id": 1,
  "name": "Sitio Centro",
  "location": "Av. Principal 12",
  "maxPowerKw": 22.0
}
```

- **Códigos:** `201` creado · `400` `maxPowerKw <= 0` · `422` cuerpo inválido.

### S2. Listar sitios (US-01)

- **Método y ruta:** `GET /sites`
- **Descripción:** devuelve todos los sitios registrados.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
[
  { "id": 1, "name": "Sitio Centro", "location": "Av. Principal 12", "maxPowerKw": 22.0 },
  { "id": 2, "name": "Sitio Norte", "location": "Calle Universitaria 5", "maxPowerKw": 11.0 }
]
```

- **Códigos:** `200` correcto.

### S3. Obtener un sitio (US-01, US-06)

- **Método y ruta:** `GET /sites/{siteId}`
- **Descripción:** devuelve un sitio concreto. Es una de las dos llamadas internas que hace Charging Service (ver sección 5).
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
{
  "id": 1,
  "name": "Sitio Centro",
  "location": "Av. Principal 12",
  "maxPowerKw": 22.0
}
```

- **Códigos:** `200` correcto · `404` sitio no encontrado.

### S4. Actualizar la potencia máxima de un sitio (US-01, US-06)

- **Método y ruta:** `PATCH /sites/{siteId}/power`
- **Descripción:** cambia `maxPowerKw`. El nuevo límite se usa la próxima vez que se genere un horario.
- **Cuerpo de ejemplo:**

```json
{ "maxPowerKw": 30.0 }
```

- **Respuesta `200`:**

```json
{
  "id": 1,
  "name": "Sitio Centro",
  "location": "Av. Principal 12",
  "maxPowerKw": 30.0
}
```

- **Códigos:** `200` actualizado · `400` potencia no positiva · `404` sitio no encontrado · `422` cuerpo inválido.

### S5. Registrar un cargador en un sitio (US-02)

- **Método y ruta:** `POST /sites/{siteId}/chargers`
- **Descripción:** añade un cargador simulado al sitio. El identificador lo genera Sites Service y el estado inicial es `disponible`.
- **Cuerpo de ejemplo:**

```json
{ "nominalPowerKw": 11.0 }
```

- **Respuesta `201`:**

```json
{
  "id": 3,
  "siteId": 1,
  "nominalPowerKw": 11.0,
  "status": "disponible"
}
```

- **Códigos:** `201` creado · `400` potencia nominal no positiva · `404` sitio no encontrado · `422` cuerpo inválido.

### S6. Listar los cargadores de un sitio (US-02, US-06)

- **Método y ruta:** `GET /sites/{siteId}/chargers`
- **Descripción:** devuelve los cargadores del sitio con su estado simulado. Es la segunda llamada interna de Charging Service.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
[
  { "id": 3, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible" },
  { "id": 4, "siteId": 1, "nominalPowerKw": 11.0, "status": "ocupado" }
]
```

- **Códigos:** `200` correcto · `404` sitio no encontrado.

## 4. Endpoints de Charging Service

### C0. Health

- **Método y ruta:** `GET /health`
- **Respuesta `200`:** `{ "service": "charging", "status": "ok" }`
- Se usa con los healthchecks de Docker Compose y con el panel de estado del frontend.

### C1. Registrar un vehículo (US-03)

- **Método y ruta:** `POST /vehicles`
- **Descripción:** registra un vehículo simulado asociado a un conductor simulado (`driverId`).
- **Cuerpo de ejemplo:**

```json
{
  "plate": "1234-ABC",
  "model": "Renault Zoe",
  "batteryCapacityKwh": 52.0,
  "driverId": "driver-1"
}
```

- **Respuesta `201`:**

```json
{
  "id": 7,
  "plate": "1234-ABC",
  "model": "Renault Zoe",
  "batteryCapacityKwh": 52.0,
  "driverId": "driver-1"
}
```

- **Códigos:** `201` creado · `409` matrícula duplicada · `422` cuerpo inválido.

### C2. Listar vehículos (US-03)

- **Método y ruta:** `GET /vehicles?driverId=driver-1`
- **Descripción:** devuelve los vehículos de un conductor. El filtro `driverId` es opcional.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
[
  { "id": 7, "plate": "1234-ABC", "model": "Renault Zoe", "batteryCapacityKwh": 52.0, "driverId": "driver-1" }
]
```

- **Códigos:** `200` correcto.

### C3. Enviar una solicitud de recarga (US-04)

- **Método y ruta:** `POST /requests`
- **Descripción:** registra la intención de recarga en estado `pendiente`. Todavía no consume potencia.
- **Cuerpo de ejemplo:**

```json
{
  "vehicleId": 7,
  "siteId": 1,
  "startTime": "2026-12-01T09:00:00",
  "durationMin": 90
}
```

- **Respuesta `201`:**

```json
{
  "id": 12,
  "vehicleId": 7,
  "siteId": 1,
  "startTime": "2026-12-01T09:00:00",
  "durationMin": 90,
  "status": "pendiente"
}
```

- **Códigos:** `201` creado · `400` vehículo inexistente o datos inválidos · `404` sitio inexistente · `503` Sites no disponible · `422` cuerpo inválido.

### C4. Listar solicitudes (US-04)

- **Método y ruta:** `GET /requests?driverId=driver-1`
- **Descripción:** devuelve las solicitudes, opcionalmente filtradas por conductor o por sitio (`siteId`).
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
[
  {
    "id": 12,
    "vehicleId": 7,
    "siteId": 1,
    "startTime": "2026-12-01T09:00:00",
    "durationMin": 90,
    "status": "programada"
  }
]
```

- **Códigos:** `200` correcto.

### C5. Generar un horario de recarga (US-05, US-06)

- **Método y ruta:** `POST /schedules/generate`
- **Descripción:** ordena las solicitudes pendientes del sitio por hora de inicio y asigna cargadores respetando `maxPowerKw`. El resultado es determinista.
- **Cuerpo de ejemplo:**

```json
{ "siteId": 1 }
```

- **Respuesta `200`:**

```json
{
  "siteId": 1,
  "assignments": [
    {
      "requestId": 12,
      "chargerId": 3,
      "startTime": "2026-12-01T09:00:00",
      "endTime": "2026-12-01T10:30:00",
      "powerKw": 11.0,
      "status": "programada"
    }
  ],
  "unassigned": [
    { "requestId": 13, "status": "rechazada", "reason": "sin potencia disponible" }
  ]
}
```

- **Códigos:** `200` horario generado · `404` sitio no encontrado · `503` Sites no disponible · `422` cuerpo inválido.

Nota: Charging no guarda una copia de `maxPowerKw`; lo consulta a Sites durante la generación. Por eso no aparece en la respuesta. Los motivos reales devueltos en `unassigned.reason` son `hora de inicio inválida`, `potencia individual superior al límite del sitio`, `sin potencia disponible` y `sin cargador disponible`.

### C6. Obtener el horario generado (US-05)

- **Método y ruta:** `GET /schedules/{siteId}`
- **Descripción:** devuelve el último horario generado para el sitio.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:** la misma estructura que C5.
- **Códigos:** `200` correcto · `404` no hay horario para ese sitio.

### C7. Ver sesiones y su estado (US-07, US-08)

- **Método y ruta:** `GET /sessions?driverId=driver-1&siteId=1`
- **Descripción:** lista las sesiones con su estado. Ambos filtros son opcionales: el conductor usa `driverId` y el operador usa `siteId`.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
[
  {
    "id": 20,
    "requestId": 12,
    "siteId": 1,
    "chargerId": 3,
    "startTime": "2026-12-01T09:00:00",
    "endTime": "2026-12-01T10:30:00",
    "status": "programada"
  }
]
```

- **Códigos:** `200` correcto.

Los estados definidos en el contrato son `programada`, `enCurso`, `completada` y `cancelada` (US-07). Los endpoints implementados solo producen `programada` al generar el horario y `cancelada` al cancelar una sesión; no existe un endpoint que avance a `enCurso` ni a `completada`. Esa transición queda fuera del MVP.

### C8. Cancelar una sesión (US-07)

- **Método y ruta:** `DELETE /sessions/{sessionId}`
- **Descripción:** cancela una sesión programada y libera la potencia reservada. No elimina el registro, solo cambia su estado.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
{ "id": 20, "status": "cancelada" }
```

- **Códigos:** `200` cancelada · `404` sesión no encontrada · `409` la sesión no estaba programada.

### C9. Resumen de uso de un sitio (US-08)

- **Método y ruta:** `GET /summaries/{siteId}`
- **Descripción:** vista del operador con potencia usada y libre por franja y cargadores ocupados. Se calcula a partir de las asignaciones de Charging; no es un recurso de Sites Service.
- **Cuerpo de solicitud:** no aplica.
- **Respuesta `200`:**

```json
{
  "siteId": 1,
  "slots": [
    { "startTime": "2026-12-01T09:00:00", "usedPowerKw": 11.0, "freePowerKw": 11.0 },
    { "startTime": "2026-12-01T10:00:00", "usedPowerKw": 0.0, "freePowerKw": 22.0 }
  ],
  "busyChargers": [3]
}
```

- **Códigos:** `200` correcto · `404` sitio no encontrado · `503` Sites no disponible.

`freePowerKw` se calcula restando la potencia usada del `maxPowerKw` obtenido por REST de Sites en el momento de la petición. No se almacena en `charging.db`.

## 5. Llamada interna: Charging Service → Sites Service

Es la única comunicación entre servicios. Se hace con `httpx` desde Charging Service y la URL base se lee de `SITES_SERVICE_URL`: `http://sites:8001` dentro de Docker Compose y `http://localhost:8001` en ejecución local. El timeout es de 2 segundos (`services/charging/src/sites_client.py`).

| Llamada | Cuándo se usa | Motivo |
| --- | --- | --- |
| `GET /sites/{siteId}` (S3) | Al enviar una solicitud (C3), al generar un horario (C5) y al calcular un resumen (C9). | Comprobar que el sitio existe y obtener `maxPowerKw`. |
| `GET /sites/{siteId}/chargers` (S6) | Al generar un horario (C5). | Obtener los cargadores y su estado simulado. |

Ejemplo de respuesta de `GET /sites/1` usada internamente:

```json
{
  "id": 1,
  "name": "Sitio Centro",
  "location": "Av. Principal 12",
  "maxPowerKw": 22.0
}
```

Ejemplo de respuesta de `GET /sites/1/chargers` usada internamente:

```json
[
  { "id": 3, "siteId": 1, "nominalPowerKw": 11.0, "status": "disponible" },
  { "id": 4, "siteId": 1, "nominalPowerKw": 11.0, "status": "ocupado" }
]
```

### Comportamiento cuando Sites Service no está disponible

- Charging usa un tiempo de espera corto (por ejemplo 2 segundos) en las llamadas `httpx`.
- Si hay error de conexión, timeout o una respuesta distinta de `2xx`/`404`, Charging devuelve `503` con `SITES_UNAVAILABLE` y **no** crea ni modifica datos.

```json
{
  "error": {
    "code": "SITES_UNAVAILABLE",
    "message": "No se pudo consultar Sites Service; no se ha guardado la solicitud"
  }
}
```

- Si Sites responde `404`, Charging devuelve `404` con `NOT_FOUND` indicando que el sitio no existe.
- No hay reintentos automáticos, circuit breaker ni caché: al ser dos servicios locales, se prefiere un error claro y simple.

## 6. Trazabilidad con las historias de usuario

| Historia | Endpoints principales |
| --- | --- |
| US-01 Crear sitio con límite | S1, S2, S3, S4 |
| US-02 Registrar cargadores | S5, S6 |
| US-03 Registrar vehículo | C1, C2 |
| US-04 Solicitar sesión | C3, C4 (más S3) |
| US-05 Generar horario | C5, C6 (más S3, S6) |
| US-06 Respetar el límite | C5, C9 (más S4, S3) |
| US-07 Ver y cancelar sesiones | C7, C8 |
| US-08 Supervisar el uso del sitio | C7, C9 |

El frontend implementa vistas para todas las historias de la tabla anterior y consume estos mismos endpoints; no añade reglas de negocio. Todo lo descrito aquí es alcance del MVP. No se incluyen autenticación, facturación, OCPP ni integración con hardware real.
