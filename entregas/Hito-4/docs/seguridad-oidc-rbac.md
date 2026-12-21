# Seguridad, OIDC, RBAC y Secrets — Hito 4

## Identidad OIDC

Se creó una app registration y su service principal para el CD. No se creó `client_secret`.

La federated credential es flexible y tiene en cuenta que:

- El CD se activa con `workflow_run`, no con `push`.
- El repositorio se creó después del 15/07/2026 y usa `sub` inmutable con IDs de owner y repository.
- Azure no permite filtrar `event_name` en esta credencial; se restringe el flujo con `job_workflow_ref` y con las condiciones del workflow.

Expresión comprobada, con identificadores omitidos:

```text
claims['sub'] matches 'repo:Haitaam@<OWNER_ID>/voltshare@<REPO_ID>:*'
and claims['repository_id'] eq '<REPO_ID>'
and claims['repository_owner_id'] eq '<OWNER_ID>'
and claims['job_workflow_ref'] matches 'Haitaam/voltshare/.github/workflows/cd.yml@refs/heads/main'
```

Issuer: `https://token.actions.githubusercontent.com`. Audiencia: `api://AzureADTokenExchange`.

## RBAC mínimo

| Necesidad | Ámbito | Rol |
|---|---|---|
| `terraform plan` | `rg-voltshare-hito3` | `Reader` |
| Backend Terraform | Container `tfstate` | Sin rol adicional: se usa `ARM_ACCESS_KEY` |
| Despliegue local en VM | Sin API de Azure | Sin rol adicional |

No se concedió Contributor sobre el Resource Group.

## GitHub Secrets

Configurados y verificados por nombre, sin valores:

```text
ARM_SUBSCRIPTION_ID
ARM_CLIENT_ID
ARM_TENANT_ID
ARM_ACCESS_KEY
TF_VAR_ADMIN_USERNAME
TF_VAR_SSH_PUBLIC_KEY
TF_VAR_AUTHORIZED_IP
```

`GITHUB_TOKEN` es automático y se usa solo con `packages: read` para GHCR.

No hay credenciales en YAML, scripts, documentación ni logs. Los archivos del dossier no contienen valores sensibles.
