# Documentación de arquitectura

Esta carpeta contiene las decisiones y descripciones de la arquitectura de VoltShare. La visión general está en el [README principal](../../README.md).

## Documentos

| Documento | Estado | Descripción |
| --- | --- | --- |
| [architecture.md](architecture.md) | Definida | Arquitectura del MVP: componentes, propiedad de datos, flujos y atributos de calidad |
| [ADR-001-technology-stack.md](ADR-001-technology-stack.md) | Aceptada | Decisión del stack tecnológico inicial |
| [ADR-002-cloud-native-deployment.md](ADR-002-cloud-native-deployment.md) | Aceptada e implementada | Empaquetado Docker, tercer contenedor Streamlit, volúmenes y publicación en GHCR (Hito 2) |
| [ADR-003-continuous-delivery.md](ADR-003-continuous-delivery.md) | Aceptada; pendiente de validación externa | CD tras CI, auditoría Reconciler, runner privado, GHCR y rollback (Hito 4) |
| Contexto y vistas C4 | Pendiente | Vista de contexto y contenedores más detallada |
| [Contratos por servicio](../api/api-specification.md) | Definida e implementada | Detalle de endpoints, cuerpos, respuestas y errores |

## Convenciones

- Una Architecture Decision Record (ADR) por decisión importante, con nombre `ADR-000-titulo.md`.
- Los diagramas se escriben en Mermaid para que se vean directamente en GitHub.
- Cada servicio bajo `services/` documenta su responsabilidad, API y datos propios allí mismo.

## Estado de la documentación

- [x] Stack tecnológico — ADR-001
- [x] Límites de servicios y propiedad de datos — architecture.md
- [x] Modelo de empaquetado y entorno local — ADR-002
- [x] Despliegue académico en Azure — [infra/README.md](../../infra/README.md) (Hito 3)
- [x] Diseño de CD y auditoría Reconciler — [ADR-003](ADR-003-continuous-delivery.md) (Hito 4)
- [ ] Seguridad y multi-tenancy
