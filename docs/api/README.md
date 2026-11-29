# API documentation

This folder will contain the external and internal API contracts of VoltShare.

## Contents

| Document | Status | Description |
| --- | --- | --- |
| [Especificación REST del MVP](api-specification.md) | Definida | Contratos de `sites` y `charging`, errores y llamada interna |
| Public API | Planned | Endpoints used by web/mobile clients and partners |
| Llamada interna Charging → Sites | Definida | En `api-specification.md`, sección 5 |
| Events | Planned | Event topics and payload schemas |

## Proposed conventions

- API-first design: the contract is defined before the implementation.
- One file per resource or service, e.g. `bookings.md`, `chargers.md`.
- Document each endpoint with: method, path, authentication, request, response and errors.
- Use OpenAPI (version to be decided with the stack) as the source of truth once the stack is fixed.

## To be filled in Hito 2

- [ ] Authentication / authorization scheme
- [ ] Versioning strategy
- [x] Error format — `api-specification.md`, sección 2
- [ ] Rate limits
