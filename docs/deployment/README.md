# Despliegue y operación — Hito 4

Esta carpeta documenta el despliegue continuo del Hito 4. **La aplicación no está desplegada en Azure en esta fase**: solo se ha implementado el pipeline local y su documentación.

## Componentes

| Archivo | Función |
|---|---|
| `.github/workflows/cd.yml` | Trigger `workflow_run`, auditoría Reconciler y despliegue desde GHCR. |
| `compose.deploy.yaml` | Override que sustituye `build` por `image` desde GHCR y fija `name: voltshare`. |
| `scripts/deploy-hito4.sh` | Descarga imágenes, levanta contenedores, comprueba healthchecks y hace rollback. |
| `docs/architecture/ADR-003-continuous-delivery.md` | Decisión técnica y alternativas rechazadas. |

## Flujo

1. `ci.yml` termina con éxito en `main`.
2. `cd.yml` recibe el evento `workflow_run` y verifica conclusión, evento `push`, rama `main` y repositorio propio.
3. `reconciler-audit` hace checkout del commit exacto, configura Terraform, inicializa el backend y ejecuta `plan -detailed-exitcode`.
   - `0`: continúa.
   - `2`: drift/cambios; bloquea.
   - `1`/otro: error; bloquea.
4. `deploy` usa un runner `self-hosted, linux, hito4`, resuelve el tag SHA publicado por CI, hace login en GHCR y ejecuta el script de despliegue.
5. El script conserva los volúmenes `sites-data` y `charging-data` y verifica `/health` de `sites`, `/health` de `charging` y `/_stcore/health` de `frontend`.

## Acceso privado

La VM `voltshare-hito3-vm` no tiene IP pública. El despliegue requiere un runner dentro de la VNet. La opción recomendada es una VM dedicada en la subnet privada con la etiqueta `hito4`. Reutilizar la VM actual es posible, pero el runner compartiría host con la aplicación y los datos SQLite.

El runner necesita salida HTTPS hacia:

- `github.com` y dominios de Actions;
- `ghcr.io`.

También necesita Docker Engine, el plugin `docker compose`, `curl` y la etiqueta `hito4` registrada en GitHub. No se abre ningún puerto entrante nuevo. El detalle exacto de OIDC, RBAC, Secrets y runner está en [`docs/evidence/hito4-oidc-rbac.md`](../evidence/hito4-oidc-rbac.md).

## Rollback

`scripts/deploy-hito4.sh` guarda el tag anterior en `.hito4-previous-tag`. Si falla el despliegue o los healthchecks, vuelve a desplegar ese tag. No elimina volúmenes ni contenedores ajenos.

Para hacer rollback manual:

```bash
IMAGE_TAG=<tag-anterior> bash scripts/deploy-hito4.sh
```

## Secrets y permisos

Ver `docs/evidence/hito4-cd-validation.md`, `docs/evidence/hito4-oidc-rbac.md` y la ADR-003. No se almacenan valores sensibles en este repositorio.

## Estado

Implementado y con configuración externa aplicada: GitHub Secrets, app OIDC, federated credential, rol `Reader` y runner `voltshare-hito4-vm` online. Pendiente de validar el intercambio OIDC y el despliegue real. No se ha ejecutado todavía un despliegue satisfactorio.
