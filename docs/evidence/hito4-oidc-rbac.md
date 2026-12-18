# Configuración externa pendiente: OIDC, RBAC, Secrets y runner — Hito 4

Este documento no registra una configuración realizada. Recoge **exactamente qué debe configurarse fuera del repositorio** para que el CD implementado pueda ejecutarse. No contiene valores sensibles.

## 1. OIDC para Azure

El workflow `cd.yml` usa `azure/login@v2` con `client-id`, `tenant-id` y `subscription-id` desde GitHub Secrets. Requiere una aplicación en Azure AD y una credencial federada.

Pasos previstos:

1. Crear una app registration en Azure AD (nombre elegido por el estudiante, por ejemplo `<app-voltshare-cd>`).
2. Crear una **federated credential** con:
   - proveedor: GitHub Actions;
   - organización/usuario: `Haitaam`;
   - repositorio: `voltshare`;
   - entidad: `workflow`;
   - workflow: `cd.yml`;
   - rama: `main`.
3. Guardar el `client-id`, `tenant-id` y `subscription-id` como GitHub Secrets.
4. No guardar `client_secret`: no se usa porque el flujo es OIDC.

Estado: **pendiente**. No se ha creado la aplicación ni la credencial federada.

## 2. Roles Azure mínimos

| Necesidad | Ámbito | Rol mínimo | Estado |
|---|---|---|---|
| `terraform plan` en `reconciler-audit` | `rg-voltshare-hito3` | `Reader` | Pendiente |
| Backend Terraform State | `tfstate` container en `voltsharetfstatee2e` | No requiere rol si se usa `ARM_ACCESS_KEY`; si se migra a OIDC, `Storage Blob Data Contributor` | Pendiente solo en el escenario OIDC backend |
| Despliegue local por runner en la VM | No requiere API de Azure | Sin rol adicional | Preparado |
| Alternativa futura `az vm run-command` | VM `voltshare-hito3-vm` | `Virtual Machine Contributor` | No implementada |

El CD implementado **no** usa `terraform apply` ni modifica Azure durante el despliegue; el runner ejecuta Docker localmente en la VM. Por eso no se solicita Contributor sobre el Resource Group.

## 3. GitHub Secrets necesarios

| Secret | Uso | Estado |
|---|---|---|
| `ARM_SUBSCRIPTION_ID` | Suscripción de Azure y `azure/login` | Falta |
| `ARM_CLIENT_ID` | App registration OIDC | Falta |
| `ARM_TENANT_ID` | Tenant de Azure AD | Falta |
| `ARM_ACCESS_KEY` | Clave del Storage Account del backend Terraform | Falta |
| `TF_VAR_ADMIN_USERNAME` | Variable `admin_username` de Terraform | Falta |
| `TF_VAR_SSH_PUBLIC_KEY` | Variable `ssh_public_key` de Terraform | Falta |
| `TF_VAR_AUTHORIZED_IP` | Variable `authorized_ip` de Terraform | Falta |

`GITHUB_TOKEN` es automático y se usa solo para GHCR con `packages: read`.

No se han creado secrets y no se han escrito valores en archivos.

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

Estado: **pendiente**. No se ha registrado ningún runner.

La opción recomendada es un runner dedicado en la subnet privada. Reutilizar la VM de aplicación es posible pero el runner compartiría host con los volúmenes SQLite y el daemon Docker; debe evaluarse como riesgo.

## 5. Backend y provider

- Backend: `azurerm` con clave `voltshare-hito3.tfstate`, cuenta `voltsharetfstatee2e`, container `tfstate`, RG `rg-voltshare-hito3`.
- El workflow usa `ARM_ACCESS_KEY` en `terraform init` y fuerza `use_oidc=false` solo en esa inicialización.
- El provider Azure usa OIDC únicamente durante `terraform plan`, mediante `ARM_USE_OIDC=true` en ese step.

Estado: configuración preparada; ejecución real pendiente de secretos y permisos.

## 6. Verificación pendiente

- Intercambio de token OIDC.
- Asignación de roles.
- Acceso al blob del State.
- Registro del runner.
- Ejecución real de `plan` y `deploy`.

Ninguna de estas acciones se ha realizado en esta fase.
