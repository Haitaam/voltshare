# Documentación de la API

En esta carpeta se recogen los contratos REST previstos para `sites` y `charging`, incluida la llamada interna entre ambos servicios.

## Contenido

| Documento | Estado | Descripción |
| --- | --- | --- |
| [Especificación REST del MVP](api-specification.md) | Definida | Endpoints, cuerpos, respuestas y errores de los dos servicios |
| Llamada interna Charging → Sites | Definida | `api-specification.md`, sección 5 |
| API pública externa | Fuera del MVP | No prevista |
| Eventos | Fuera del MVP | No previstos |

## Convenciones acordadas

- Se sigue un enfoque *API-first*: primero se define el contrato y después se implementa.
- Los campos van en camelCase (`maxPowerKw`, `siteId`, `startTime`, `durationMin`).
- Los errores de negocio usan un sobre con `error.code`, `error.message` y `error.details`.
- No hay autenticación: `driverId` identifica a un conductor simulado.
- No hay API Gateway: el cliente conoce las dos URL base.

## Fuera del alcance

- Autenticación y autorización reales.
- Versionado de la API.
- Límites de tasa (*rate limits*).
