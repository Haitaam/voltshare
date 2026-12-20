# Configuración externa pendiente: OIDC, RBAC, Secrets y runner — Hito 4

Este documento registra la configuración externa realizada para que el CD funcione. No contiene valores sensibles.

## 1. OIDC para Azure

El workflow `cd.yml` usa `azure/login@v2` con `client-id`, `tenant-id` y `subscription-id` desde GitHub Secrets.

**Punto crítico:** el CD se activa con `workflow_run`, no con `push`. Azure no permite filtrar `event_name` en una credencial federada flexible; se restringe el flujo mediante `job_workflow_ref` y las condiciones del workflow. El repositorio se creó el 2026-11-29, después del 2026-07-15, por lo que el claim `sub` usa el formato inmutable con IDs de owner y repository.

La credencial flexible creada comprueba:

```text
claims['sub'] matches 'repo:Haitaam@<OWNER_ID>/voltshare@<REPO_ID>:*'
and claims['repository_id'] eq '<REPO_ID>'
and claims['repository_owner_id'] eq '<OWNER_ID>'
and claims['job_workflow_ref'] matches 'Haitaam/voltshare/.github/workflows/cd.yml@refs/heads/main'
```

Se creó la app `voltshare-hito4-cd`, su service principal, la credencial flexible `github-cd-workflow-run` (issuer `https://token.actions.githubusercontent.com`, audiencia `api://AzureADTokenExchange`) y se guardó su client-id en `ARM_CLIENT_ID`. No se creó `client_secret`.

Estado: **configurado**. Pendiente de validación con la ejecución real del CD.

## 2. Roles Azure mínimos

| Necesidad | Ámbito | Rol mínimo | Estado |
|---|---|---|---|
| `terraform plan` en `reconciler-audit` | `rg-voltshare-hito3` | `Reader` | Asignado al service principal |
| Backend Terraform State | `tfstate` container en `voltsharetfstatee2e` | No requiere rol si se usa `ARM_ACCESS_KEY`; si se migra a OIDC, `Storage Blob Data Contributor` | Pendiente solo en el escenario OIDC backend |
| Despliegue local por runner en la VM | No requiere API de Azure | Sin rol adicional | Preparado |
| Alternativa futura `az vm run-command` | VM `voltshare-hito3-vm` | `Virtual Machine Contributor` | No implementada |

El CD implementado **no** usa `terraform apply` ni modifica Azure durante el despliegue; el runner ejecuta Docker localmente en la VM. Por eso no se solicita Contributor sobre el Resource Group.

## 3. GitHub Secrets necesarios

| Secret | Uso | Estado |
|---|---|---|
| `ARM_SUBSCRIPTION_ID` | Suscripción de Azure y `azure/login` | Configurado |
| `ARM_CLIENT_ID` | App registration OIDC | Configurado |
| `ARM_TENANT_ID` | Tenant de Azure AD | Configurado |
| `ARM_ACCESS_KEY` | Clave del Storage Account del backend Terraform | Configurado |
| `TF_VAR_ADMIN_USERNAME` | Variable `admin_username` de Terraform | Configurado |
| `TF_VAR_SSH_PUBLIC_KEY` | Variable `ssh_public_key` de Terraform | Configurado |
| `TF_VAR_AUTHORIZED_IP` | Variable `authorized_ip` de Terraform | Configurado |

`GITHUB_TOKEN` es automático y se usa solo para GHCR con `packages: read`.

Los siete secrets están configurados. Se obtuvieron de Azure y se guardaron con `gh secret set` sin mostrar valores. No se han escrito secretos en archivos. La primera ejecución real del CD falló en `azure/login` porque `ARM_CLIENT_ID` aún no existía; ya fue corregido.

## 4. Runner self-hosted

El job `deploy` exige:

```text
runs-on: [self-hosted, linux, hito4]
```

Requisitos del runner:

- Linux con Docker Engine y plugin `docker compose`.
- `curl` disponible para healthchecks.
- Salida HTTPS hacia `github.com` y `ghcr.io`.
- Acceso al workspace donde se hace checkout del repositorio.
- Etiqueta `hito4` registrada en GitHub.
- Sin IP pública nueva ni reglas de red adicionales.

Estado: **registrado en la VM existente**, nombre `voltshare-hito4-vm`, etiquetas `self-hosted`, `Linux`, `X64`, `hito4`, estado `online`. No se creó IP pública ni regla de red. El runner comparte host con Docker y los volúmenes SQLite; es el riesgo aceptado para el entorno académico. Una VM dedicada seguiría siendo la opción más aislada.

## 5. Backend y provider

- Backend: `azurerm` con clave `voltshare-hito3.tfstate`, cuenta `voltsharetfstatee2e`, container `tfstate`, RG `rg-voltshare-hito3`.
- El workflow usa `ARM_ACCESS_KEY` en `terraform init` y fuerza `use_oidc=false` solo en esa inicialización.
- El provider Azure usa OIDC únicamente durante `terraform plan`, mediante `ARM_USE_OIDC=true` en ese step.

Estado: **verificado en ejecución real**. El run CD `50413093737` completó `azure/login`, `terraform init`, `terraform plan -detailed-exitcode` y el despliegue.

## 6. Verificación completada

- Intercambio de token OIDC con `event_name=workflow_run` y `job_workflow_ref` de `cd.yml`: correcto.
- Acceso al backend remoto con `ARM_ACCESS_KEY`: correcto.
- `terraform init` y `plan` reales: correctos, sin drift.
- Runner `voltshare-hito4-vm` online con etiqueta `hito4`: correcto.
- Despliegue de las tres imágenes GHCR por tag SHA: correcto.
- Healthchecks en la VM: correctos.

Detalle de la ejecución en [`hito4-cd-validation.md`](hito4-cd-validation.md).
