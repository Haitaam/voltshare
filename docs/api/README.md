# API documentation

This folder will contain the external and internal API contracts of VoltShare.

## Contents

| Document | Status | Description |
| --- | --- | --- |
| Public API | Planned | Endpoints used by web/mobile clients and partners |
| Service APIs | Planned | Internal service-to-service contracts |
| Events | Planned | Event topics and payload schemas |

## Proposed conventions

- API-first design: the contract is defined before the implementation.
- One file per resource or service, e.g. `bookings.md`, `chargers.md`.
- Document each endpoint with: method, path, authentication, request, response and errors.
- Use OpenAPI (version to be decided with the stack) as the source of truth once the stack is fixed.

## To be filled in Hito 2

- [ ] Authentication / authorization scheme
- [ ] Versioning strategy
- [ ] Error format
- [ ] Rate limits
