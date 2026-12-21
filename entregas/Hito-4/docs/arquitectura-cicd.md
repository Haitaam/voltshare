# Arquitectura y flujo CI/CD — Hito 4

El flujo conecta los artefactos del Hito 2 con la infraestructura del Hito 3.

```text
CI (ci.yml, push/main)
  → workflow_run completado
  → cd.yml valida success / push / main / repositorio propio
  → reconciler-audit
      checkout del head_sha exacto
      Terraform 1.17.2
      azure/login OIDC
      terraform init backend remoto
      terraform plan -detailed-exitcode
  → deploy
      runner self-hosted etiqueta hito4
      login GHCR con GITHUB_TOKEN
      resolver tag SHA
      compose.yaml + compose.deploy.yaml
      deploy-hito4.sh
      healthchecks y rollback
```

## Seguridad del trigger

- `on.workflow_run.workflows: ["CI"]`
- `types: [completed]`
- `branches: [main]`
- Condición del job: conclusión `success`, evento original `push`, rama `main` y repositorio de origen igual al repositorio propio.
- No se ejecuta para PRs, CI fallido o cancelado.
- `concurrency` con grupo fijo y `cancel-in-progress: false` evita auditorías simultáneas contra el mismo State.
- `persist-credentials: false` en los checkout.

## Permisos

| Job | Permisos |
|---|---|
| `reconciler-audit` | `contents: read`, `id-token: write` |
| `deploy` | `contents: read`, `packages: read` |

No se usan `contents: write` ni `packages: write` en el CD.

## Despliegue

- Imágenes publicadas en GHCR con tags `sha-<7>` y `latest`.
- El deploy resuelve primero `sha-<short>` y luego `sha-<sha-completo>`.
- La ruta GHCR se usa en minúsculas: `ghcr.io/haitaam/...`.
- `compose.deploy.yaml` fija `name: voltshare` para conservar los volúmenes.
- `docker compose up -d --no-build` realiza reemplazo inmutable de los tres contenedores.
- No se usa `--remove-orphans` para no afectar a contenedores ajenos.
- Healthchecks y rollback: ver [healthchecks-rollback.md](healthchecks-rollback.md).

El código correspondiente está en [`../config/cd.yml`](../config/cd.yml) y [`../config/compose.deploy.yaml`](../config/compose.deploy.yaml).
