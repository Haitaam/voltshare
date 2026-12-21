# Validaciones y resultados de tests — Hito 4

## Validaciones locales

| Validación | Resultado |
|---|---|
| PyYAML sobre `ci.yml`, `cd.yml`, `compose.yaml`, `compose.deploy.yaml` | 4/4 correctos |
| `python scripts/validate_hito4.py` | 31/31 checks OK |
| `pytest -q tests/test_hito4_cd.py` | 5 passed |
| `pytest -q` | 155 passed, 1 warning no funcional de Starlette |
| `ruff check .` | All checks passed |
| Simulación de exit codes | `0→exit 0`, `2→exit 1`, `1→exit 1`, `7→exit 1` |
| Enlaces relativos del dossier | 0 rotos |
| Escaneo de secretos en documentación nueva | Sin valores sensibles |

La primera ejecución completa de pytest tuvo un timeout intermitente en `test_ui.py`; el test aislado pasó y la segunda ejecución completa terminó en 155 passed.

## Validaciones reales

| Validación | Resultado |
|---|---|
| Trigger `workflow_run` tras CI | Verificado en runs `50413093737` y `50663935548` |
| OIDC con evento `workflow_run` | Verificado: `azure/login` terminó correctamente |
| `terraform init` y `plan -detailed-exitcode` | Verificados en el job `Auditoría Reconciler` |
| Resolución de tag SHA en GHCR | Verificada: `sha-70eaf64`, `sha-9230aaa`, `sha-1d12e50` |
| Despliegue de tres contenedores | Verificado en la VM |
| Healthchecks | Verificados |
| Rollback y restauración | Verificados sin pérdida de volúmenes |

Código de validación: [`../config/validate_hito4.py`](../config/validate_hito4.py) y [`../config/test_hito4_cd.py`](../config/test_hito4_cd.py).

## No ejecutado

- `terraform apply` ni `destroy` manual para esta entrega.
- Nuevos despliegues tras la validación final.
- Creación de IP pública o apertura de puertos.
- Modificación de Azure beyond el CD autorizado.
