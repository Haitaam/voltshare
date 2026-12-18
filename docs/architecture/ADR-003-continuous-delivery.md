# ADR-003: Despliegue Continuo y auditoría Reconciler

- **Estado:** Aceptada, implementada a nivel local; pendiente de validación externa.
- **Hito:** Hito 4.
- **Relacionada:** [ADR-002](ADR-002-cloud-native-deployment.md), [infra/README.md](../../infra/README.md).

## 1. Contexto

El Hito 2 publica tres imágenes en GHCR desde `push` a `main` (`sites`, `charging` y `frontend`, tags SHA y `latest`). El Hito 3 aprovisiona una VM Ubuntu 22.04 en Azure con Docker, una VNet con subnet pública y privada, NSGs restrictivos y un backend Terraform remoto.

La VM del Hito 3 **no tiene IP pública**. El NSG público solo permite SSH (22) y Streamlit (8501) desde una única IP `/32`; los puertos internos 8001 y 8002 no están expuestos a Internet. Por tanto, un runner hospedado por GitHub no puede conectarse directamente a la VM.

El requisito del Hito 4 exige CD automático tras CI, auditoría previa del Reconciler Pattern con `terraform plan -detailed-exitcode`, secretos en GitHub Secrets, mínimo privilegio y residencia europea de datos.

## 2. Decisión

1. **Activación:** `.github/workflows/cd.yml` se dispara con `workflow_run` cuando el workflow `CI` termina. Solo continúa si la conclusión es `success`, el evento original fue `push`, la rama es `main` y el repositorio de origen es el propio.
2. **Auditoría Reconciler:** job `reconciler-audit` en `ubuntu-latest` que:
   - hace checkout del `head_sha` exacto de la ejecución de CI;
   - usa Terraform `1.17.2` fijado;
   - inicializa el backend `azurerm` existente;
   - ejecuta `terraform plan -input=false -no-color -detailed-exitcode` sin `-lock=false`;
   - interpreta `0` como sincronizado, `2` como drift/cambios y bloquea, y `1`/otro como error y bloquea.
3. **Despliegue:** job `deploy` depende obligatoriamente de `reconciler-audit`. Se ejecuta en un runner etiquetado `self-hosted, linux, hito4`, dentro de la VNet, sin IP pública nueva.
4. **Imágenes:** se consumen por tag SHA aprobado por CI (`sha-<short>` o `sha-<sha completo>`), no solo `latest`. `compose.deploy.yaml` sobrescribe solo `image` y `pull_policy`; la configuración de servicios, healthchecks y volúmenes se hereda de `compose.yaml`.
5. **Actualización:** reemplazo inmutable de contenedores mediante `docker compose up -d --no-build` sobre los tag SHA. No se usa `--remove-orphans` para no afectar a contenedores ajenos al proyecto.
6. **Rollback:** `scripts/deploy-hito4.sh` guarda el tag anterior y, si falla el despliegue o los healthchecks, vuelve al tag previo. No borra volúmenes.
7. **Autenticación:** OIDC preferido para el provider Azure; la clave del Storage Account del State se entrega mediante el secreto `ARM_ACCESS_KEY`. GitHub Actions usa `contents: read`, `id-token: write` y `packages: read`, sin `contents: write`.
8. **RGPD:** las regiones configuradas son `spaincentral` (Resource Group) y `belgiumcentral` (VM, Storage Account y datos), ambas en la Unión Europea. La residencia europea no equivale por sí sola a cumplimiento RGPD completo.

## 3. Alternativas rechazadas

| Alternativa | Motivo de rechazo |
|---|---|
| Runner hospedado por GitHub desplegando por SSH | La VM no tiene IP pública y el NSG no autoriza la IP de GitHub. Abrir SSH sería innecesario e inseguro. |
| Añadir IP pública o reglas 8001/8002 a Internet | Expondría servicios internos sin necesidad. |
| `terraform apply` automático para corregir drift | Ocultaría cambios manuales y podría destruir recursos; la auditoría debe bloquear. |
| Desplegar siempre `latest` | No es reproducible; el tag SHA del commit de CI es verificable. |
| Reconstruir imágenes en la VM | El CI ya publica artefactos; recompilar en producción rompe la trazabilidad. |

## 4. Consecuencias

- La infraestructura sigue siendo una **única VM**: no hay alta disponibilidad. El "rolling" se limita a sustituir contenedores con healthchecks.
- Reutilizar la VM actual como runner es posible pero el runner comparte host con la aplicación y los volúmenes SQLite; es un riesgo de seguridad. Se recomienda un runner dedicado en la subnet privada cuando se autorice crear infraestructura adicional.
- La estrategia está lista, pero no se ha ejecutado: faltan GitHub Secrets, configuración OIDC y registro del runner.
- No se ha ejecutado `terraform apply` ni `destroy` en esta fase.
