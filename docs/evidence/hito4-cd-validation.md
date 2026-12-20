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

## Ejecución real en GitHub Actions

Secuencia verificada:

| Run CI | Run CD | Resultado CD | Motivo |
|---|---|---|---|
| `50408873281` | `50409172777` | `failure` | `ARM_CLIENT_ID` vacío; `azure/login` falló. Deploy `skipped`. |
| `50412024541` | `50411839389` | `failure` | `terraform plan`: `Error: No configuration files` porque `infra/` aún no estaba en `main`. |
| `50412760458` | `50412327807` | `failure` | Auditoría `success`; deploy falló al resolver tags porque la ruta GHCR usaba `Haitaam` en mayúsculas. |
| `50412760458` (re-run del commit `9230aaa`) | `50413093737` | **`success`** | Auditoría `success` y deploy `success`. |

El run final `50413093737` confirma:

- Trigger `workflow_run` tras CI exitoso.
- Intercambio OIDC correcto.
- `terraform init` y `plan -detailed-exitcode` reales contra el backend remoto.
- `deploy` ejecutado solo después de la auditoría correcta.
- Imágenes resueltas por tag SHA `sha-9230aaa` en GHCR.

## Verificación real en la VM

Comandos de solo lectura ejecutados en `voltshare-hito3-vm` mediante Azure `run-command`:

```text
voltshare-sites-1     ghcr.io/haitaam/voltshare-sites:sha-9230aaa     Up (healthy)
voltshare-charging-1  ghcr.io/haitaam/voltshare-charging:sha-9230aaa  Up (healthy)
voltshare-frontend-1  ghcr.io/haitaam/voltshare-frontend:sha-9230aaa  Up (healthy)

voltshare_sites-data
voltshare_charging-data

GET http://localhost:8001/health        -> {"service":"sites","status":"ok"}
GET http://localhost:8002/health        -> {"service":"charging","status":"ok"}
GET http://localhost:8501/_stcore/health -> ok
```

## Verificación real de rollback

Se ejecutó `scripts/deploy-hito4.sh` con `IMAGE_TAG=sha-70eaf64`:

- Los tres contenedores se recrearon con ese tag.
- Los healthchecks pasaron.
- El archivo `.hito4-current-tag` quedó en `sha-70eaf64`.

Después se restauró `IMAGE_TAG=sha-9230aaa`:

- Los tres contenedores volvieron al tag de la ejecución aprobada.
- Los healthchecks pasaron de nuevo.
- Los volúmenes `voltshare_sites-data` y `voltshare_charging-data` siguieron presentes.

No se borraron volúmenes ni datos SQLite.

## Bloqueos restantes para la entrega académica

- Fila `E. A. HAITAM` de `entregas/entrega4.md` pendiente en el repositorio oficial.
- PR de entrega Hito 4 no creado.
- ZIP de entrega Hito 4 no creado.

No son bloqueos técnicos del CD; son pasos de entrega que se dejaron sin ejecutar por instrucción explícita.
