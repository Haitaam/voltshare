# Documentación de arquitectura

Esta carpeta contiene las decisiones y descripciones de la arquitectura de VoltShare. La visión general está en el [README principal](../../README.md).

## Documentos

| Documento | Estado | Descripción |
| --- | --- | --- |
| [architecture.md](architecture.md) | Definida | Arquitectura del MVP: componentes, propiedad de datos, flujos y atributos de calidad |
| [ADR-001-technology-stack.md](ADR-001-technology-stack.md) | Aceptada | Decisión del stack tecnológico inicial |
| Contexto y vistas C4 | Pendiente | Vista de contexto y contenedores más detallada |
| Contratos por servicio | Pendiente | Detalle de endpoints en `docs/api/` |

## Convenciones

- Una Architecture Decision Record (ADR) por decisión importante, con nombre `ADR-000-titulo.md`.
- Los diagramas se escriben en Mermaid para que se vean directamente en GitHub.
- Cada servicio bajo `services/` documenta su responsabilidad, API y datos propios allí mismo.

## Estado de la documentación

- [x] Stack tecnológico — ADR-001
- [x] Límites de servicios y propiedad de datos — architecture.md
- [ ] Proveedor cloud y modelo de despliegue
- [ ] Seguridad y multi-tenancy
