# Auditoría Reconciler en CI/CD — Hito 4

El job `reconciler-audit` se ejecuta antes de cualquier despliegue.

## Pasos

1. Checkout del commit exacto de la ejecución de CI (`workflow_run.head_sha`).
2. Instalación de Terraform `1.17.2`, versión fijada y compatible con los lock files del Hito 3.
3. `azure/login@v2` con OIDC.
4. `terraform -chdir=infra init -input=false -no-color` con `-backend-config` para RG, Storage Account, contenedor y clave del State.
5. `terraform -chdir=infra plan -input=false -no-color -detailed-exitcode`, con `ARM_USE_OIDC=true` limitado a este step.

No se usa `-lock=false`. No se ejecuta `terraform apply` para corregir drift.

## Códigos de salida

| Código | Significado | Resultado |
|---:|---|---|
| `0` | Infraestructura sincronizada | El job termina correctamente y permite el deploy |
| `2` | Terraform detectó cambios o drift | El job falla y bloquea el deploy |
| `1`/otro | Error de Terraform o del backend | El job falla y bloquea el deploy |

## Resultado real

- Run [`50413093737`](https://github.com/Haitaam/voltshare/actions/runs/50413093737): `Auditoría Reconciler: success`, `Deploy desde GHCR: success`.
- Run [`50663935548`](https://github.com/Haitaam/voltshare/actions/runs/50663935548): ambos jobs en `success`.

Esto verifica el uso real del backend remoto y del State correcto desde GitHub Actions. No se ha ejecutado `terraform apply` automático ni `terraform destroy`.

Código: [`../config/cd.yml`](../config/cd.yml).
