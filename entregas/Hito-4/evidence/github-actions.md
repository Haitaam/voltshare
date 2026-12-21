# Evidencias de GitHub Actions — Hito 4

## Ejecuciones válidas

| Workflow | Run | Commit | Resultado | URL |
|---|---:|---|---|---|
| CD - Hito 4 | `50413093737` | `9230aaa` | `success` | https://github.com/Haitaam/voltshare/actions/runs/50413093737 |
| CD - Hito 4 | `50663935548` | `1d12e50` | `success` | https://github.com/Haitaam/voltshare/actions/runs/50663935548 |

En ambos runs:

```text
Auditoría Reconciler: success
Deploy desde GHCR: success
```

El run `50413093737` fue la primera validación completa: OIDC, backend Terraform, `plan -detailed-exitcode`, resolución de tag SHA, deploy y healthchecks.

El run `50663935548` es la ejecución final tras publicar las evidencias documentales; volvió a completar auditoría y deploy correctamente.

## Secuencia de depuración real

| Run CD | Resultado | Motivo |
|---:|---|---|
| `50409172777` | `failure` | `ARM_CLIENT_ID` vacío; `azure/login` falló; deploy omitido |
| `50411839389` | `failure` | `infra/` no estaba en `main`; `terraform plan` dijo `No configuration files` |
| `50412327807` | `failure` | Auditoría `success`; deploy falló por ruta GHCR con `Haitaam` en mayúsculas |
| `50413093737` | **`success`** | Corregidos los tres problemas anteriores |
| `50663935548` | **`success`** | Validación final |

Esta secuencia demuestra que el bloqueo de despliegue funciona: cuando la auditoría falló, el job `Deploy desde GHCR` quedó `skipped`.

## Evidencia de trigger

El workflow `cd.yml` se activó mediante `workflow_run` tras CI en `main`, no mediante PRs ni ejecuciones fallidas. Las condiciones del job se verificaron en los runs reales.

No se muestran secretos: GitHub los enmascaró como `***` en los logs.
