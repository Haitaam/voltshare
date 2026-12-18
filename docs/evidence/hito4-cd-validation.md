# Validación local del Hito 4

Fecha: 2026-12-17.

Este archivo registra validaciones **ejecutadas localmente**. No incluye resultados de Azure, GitHub Actions con secretos, GHCR real ni despliegue real.

## Validaciones ejecutadas

| Validación | Comando / método | Resultado |
|---|---|---|
| Sintaxis YAML | PyYAML sobre `ci.yml`, `cd.yml`, `compose.yaml`, `compose.deploy.yaml` | 4/4 correctos. PyYAML 1.1 interpreta `on` como `True`; GitHub usa YAML 1.2. |
| Estructura Hito 4 | `python scripts/validate_hito4.py` | 31/31 checks OK (incluye OIDC limitado al plan, `repository_owner` y documento OIDC/RBAC). |
| Trigger y condiciones | checks 1–6 del script | `workflow_run`, `CI`, `completed`, `main`, `success`, `push`, repositorio propio. |
| Commit exacto | check 7 | `ref: workflow_run.head_sha` y `persist-credentials: false`. |
| Terraform fijado | check 8 | `1.17.2`. |
| OIDC y permisos | checks 9–10 | `azure/login@v2`, `id-token: write`, sin `contents: write`. |
| Backend remoto | check 11 | `-backend-config` con RG, cuenta, contenedor y clave del State. |
| Bloqueo normal | check 12 | No aparece `-lock=false`. |
| Sin apply/destroy | check 13 | No aparecen en `cd.yml`. |
| Reconciler | checks 14–16 | `-detailed-exitcode`, código `0` permite continuar, código `2` hace `exit 1`. |
| Dependencia | check 17 | `deploy` tiene `needs: reconciler-audit`. |
| Runner privado | check 18 | `runs-on: [self-hosted, linux, hito4]`. |
| GHCR | checks 19–20 | `packages: read`, resolución de tags SHA. |
| Compose despliegue | checks 21–23 | `name: voltshare`, `IMAGE_TAG` en las tres imágenes, `pull_policy: always`. |
| Volúmenes y health | checks 24–26 | Sin `down -v`, sin `--remove-orphans`, 3 healthchecks y rollback. |
| Puerto 8003 | check 27 | Sin referencias en los archivos nuevos del Hito 4. |
| Secretos hardcodeados | check 28 | Ninguno. |
| Tests del Hito 4 | `pytest -q tests/test_hito4_cd.py` | 5 passed. |
| Tests del proyecto | `pytest -q` | Primera ejecución: 1 fallo intermitente por timeout de `AppTest` en `test_ui.py`; rerun aislado pasó y segunda ejecución completa: 155 passed, 1 warning de Starlette (no funcional). |
| Lint | `ruff check .` | All checks passed. |
| Simulación exit codes | equivalente PowerShell de la lógica del step | `0→exit 0`, `2→exit 1`, `1→exit 1`, `7→exit 1`. |

## Ejecución real parcial en GitHub Actions

- Workflow `cd.yml` publicado en `main` en el commit `52c86c7`.
- CI ejecutado tras ese commit: run `50408873281`, conclusión `success`.
- CD ejecutado automáticamente por `workflow_run`: run `50409172777`, conclusión `failure`.
- Job `Auditoría Reconciler`: `failure` en el step `Azure login (OIDC)`.
- Job `Deploy desde GHCR`: `skipped`, porque depende de la auditoría.
- Motivo saneado del log: `ARM_CLIENT_ID` estaba vacío; `azure/login` indicó que faltaban `client-id` y `tenant-id` para el tipo `SERVICE_PRINCIPAL`. Todos los demás secrets aparecieron como `***`, sin valores expuestos.

Esta ejecución confirma que el trigger `workflow_run`, la condición de CI exitoso y el bloqueo del deploy funcionan. La auditoría real no pudo continuar hasta crear la app OIDC y configurar `ARM_CLIENT_ID`.

## Validaciones pendientes de entorno externo

| Validación | Motivo |
|---|---|
| `terraform init` y `plan` reales contra Azure | Requiere GitHub Secrets y ejecución en GitHub Actions; no se ejecutó Terraform. |
| Resolución real de tags en GHCR | Requiere `docker manifest inspect` y permisos de red/registry. |
| Ejecución del runner self-hosted | Requiere registrar un runner con etiqueta `hito4`. |
| Despliegue real y healthchecks en la VM | Requiere autorización y acceso privado. |
| Rollback real | Solo se validó la lógica local del script. |
| Permisos Azure/RBAC y OIDC | Requiere configuración externa en Azure AD y Azure. |

## Evidencias generadas

- `scripts/validate_hito4.py`
- `tests/test_hito4_cd.py`
- Salidas registradas en este documento.

No se han generado capturas ni logs de ejecución real de CD porque no se ha desplegado.
