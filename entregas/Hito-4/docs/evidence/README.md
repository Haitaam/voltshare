# Índice de evidencias — Hito 4

| Evidencia | Ubicación | Estado |
|---|---|---|
| Configuración externa OIDC/RBAC/runner | [`docs/evidence/hito4-oidc-rbac.md`](../../../../docs/evidence/hito4-oidc-rbac.md) | Disponible |
| Decisión de CD y Reconciler | [`docs/architecture/ADR-003-continuous-delivery.md`](../../../../docs/architecture/ADR-003-continuous-delivery.md) | Disponible |
| Procedimiento de despliegue y rollback | [`docs/deployment/README.md`](../../../../docs/deployment/README.md) | Disponible |
| Validaciones locales | [`docs/evidence/hito4-cd-validation.md`](../../../../docs/evidence/hito4-cd-validation.md) | Disponible |
| RGPD y residencia de datos | [`docs/evidence/hito4-rgpd.md`](../../../../docs/evidence/hito4-rgpd.md) | Disponible |
| OIDC, RBAC, Secrets y runner | [`docs/evidence/hito4-oidc-rbac.md`](../../../../docs/evidence/hito4-oidc-rbac.md) | Disponible |
| Workflow de CD | [`.github/workflows/cd.yml`](../../../../.github/workflows/cd.yml) | Implementado |
| Override de Compose | [`compose.deploy.yaml`](../../../../compose.deploy.yaml) | Implementado |
| Script de despliegue | [`scripts/deploy-hito4.sh`](../../../../scripts/deploy-hito4.sh) | Implementado |

## Pendiente

- Ejecución real del workflow en GitHub Actions con secretos.
- `terraform init` y `plan` reales en el runner.
- Registro de un runner con etiqueta `hito4` dentro de la VNet.
- Despliegue real y healthchecks en Azure.
- Capturas o logs reales de la ejecución de CD.
- Actualización de la fila `E. A. HAITAM` en `entregas/entrega4.md` del repositorio oficial mediante PR.

No se han generado evidencias simuladas.
