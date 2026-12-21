# Matriz de requisitos oficiales — Hito 4

| Requisito oficial (`hitos/hito4.md`) | Evidencia | Archivo o enlace | Estado |
|---|---|---|---|
| `cd.yml` con activación automática tras CI en `main` | Runs `50413093737` y `50663935548` | [GitHub Actions](github-actions.md), [`cd.yml`](../config/cd.yml) | COMPLETO |
| Comprobación de conclusión `success`, evento `push`, rama `main` y repositorio propio | Condiciones del job y ejecuciones reales | [Arquitectura CI/CD](../docs/arquitectura-cicd.md) | COMPLETO |
| Despliegue de imágenes desde GHCR | Contenedores con tags `sha-*` | [Despliegue GHCR](../docs/despliegue-ghcr.md), [Azure VM](azure-vm.md) | COMPLETO |
| Rolling Update o reemplazo inmutable | `up -d --no-build`, healthchecks y rollback | [Healthchecks y rollback](../docs/healthchecks-rollback.md) | COMPLETO |
| Job previo con `terraform plan -detailed-exitcode` | Job `Auditoría Reconciler` en `success` | [Reconciler](../docs/reconciler.md) | COMPLETO |
| Códigos `0`, `2` y `1` tratados correctamente | Lógica del workflow y simulación local | [Reconciler](../docs/reconciler.md), [Validaciones](validaciones.md) | COMPLETO |
| Bloqueo de despliegue si hay drift o error | Run `50412327807`: auditoría fallida y deploy `skipped` | [GitHub Actions](github-actions.md) | COMPLETO |
| Secrets en GitHub Secrets | Todos los secrets listados y OIDC verificado | [OIDC y RBAC](../docs/seguridad-oidc-rbac.md) | COMPLETO |
| Mínimo privilegio GitHub Actions y Azure | Permisos por job y rol `Reader` | [OIDC y RBAC](../docs/seguridad-oidc-rbac.md) | COMPLETO |
| Región UE y residencia de datos | `spaincentral` y `belgiumcentral`, SQLite en disco OS | [RGPD](../docs/rgpd.md) | COMPLETO como residencia documentada |
| Persistencia SQLite durante actualizaciones | Volúmenes presentes tras deploy y rollback | [Persistencia](../docs/persistencia.md), [Azure VM](azure-vm.md) | COMPLETO |

## Limitaciones que se declaran

- El runner es la VM existente del Hito 3, no una VM dedicada. Coste cero, riesgo compartido con Docker y volúmenes SQLite: [Runner privado](../docs/runner-privado.md).
- No se afirma cumplimiento RGPD legal completo, solo residencia europea documentada: [RGPD](../docs/rgpd.md).
- Hito 3 sigue pendiente de evidencia real de `terraform destroy`; este dossier no la incluye.
- No hay alta disponibilidad: es una sola VM.
