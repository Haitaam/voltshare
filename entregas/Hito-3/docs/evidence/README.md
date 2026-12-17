# Índice de evidencias — Hito 3

Este directorio contiene la documentación de evidencias del Hito 3 de VoltShare. La referencia oficial es `hitos/hito3.md` del repositorio `cvillalonga/CC-26-27`.

No se han creado imágenes simuladas. Toda salida de comando se ha saneado para omitir IDs de suscripción, IPs completas y credenciales.

## Estado de versionado

| Archivo | Situación |
|---|---|
| `hito3-reconciler-pattern.md` | Ya versionado en `main`. |
| `azure-cli-inventory.md` | Solo local; no está en `main` ni en el PR #10. |
| `azure-state-access.md` | Solo local; no está en `main` ni en el PR #10. |
| `screenshots/README.md` | Solo local; no está en `main` ni en el PR #10. |
| `hito3-apply-verification.md` | Nuevo, solo local. |
| `README.md` (este índice) | Nuevo, solo local. |
| `../README.md` (índice de la entrega) | Existe localmente y en el PR #10 abierto, aún no fusionado. |

El ZIP `VoltShare-Hito-3.zip` no se ha regenerado en esta fase, por instrucción explícita.

## Evidencias disponibles

### 1. Experimento del Reconciler Pattern

- [`hito3-reconciler-pattern.md`](hito3-reconciler-pattern.md)
- Cubre: estado deseado descrito, drift manual con Azure CLI, detección con `terraform plan` (`Plan: 0 to add, 1 to change, 0 to destroy.`) y reconciliación con `terraform apply` (`Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`), además de la verificación final de solo lectura.
- Requisito oficial demostrado: documento del experimento del Reconciler Pattern, fases 2, 3, 4 y verificación final.
- Pendiente dentro de esta evidencia: salida original del `terraform apply` inicial de la fase 1 y capturas específicas del experimento de drift. Las 10 capturas generales de infraestructura están indexadas en [`screenshots/README.md`](screenshots/README.md) y ninguna documenta el experimento.

### 2. Inventario de Azure anterior al apply de red

- [`azure-cli-inventory.md`](azure-cli-inventory.md)
- Contiene salidas reales de consultas `az` de solo lectura sobre Resource Group, VM, VNet, subnet pública, NSG público, reglas, NIC, Storage Account y contenedor `tfstate`.
- Requisito oficial demostrado: existencia real de Resource Group, cómputo, red pública y backend remoto.
- Advertencia: es un inventario **anterior** al `apply` de los 7 recursos de red; la subnet privada, las route tables y el NSG privado aparecen allí como ausentes. El estado posterior está en `hito3-apply-verification.md`.

### 3. Acceso al State remoto

- [`azure-state-access.md`](azure-state-access.md)
- Documenta el error real de permisos al intentar `az storage blob show --auth-mode login` y la posterior actualización: con el procedimiento seguro de clave en memoria se pudieron leer metadatos, ejecutar Terraform y verificar el State.
- Requisito oficial demostrado: backend remoto configurado y asegurado; aislamiento de credenciales.
- Advertencia: no se muestra contenido del State ni credenciales.

### 4. Apply autorizado de los 7 recursos de red

- [`hito3-apply-verification.md`](hito3-apply-verification.md)
- Recoge los resultados observados en consola: `fmt`, `validate`, plan `Plan: 7 to add, 0 to change, 0 to destroy.`, apply `Apply complete! Resources: 7 added, 0 changed, 0 destroyed.`, los 7 recursos creados y la verificación posterior en Azure y en `terraform state list`.
- Requisito oficial demostrado: capa de red completa (subnet privada, route tables, asociaciones y NSG privado), backend operativo y lock liberado.
- Advertencia: es una transcripción saneada de la salida observada, no un log original recuperado de disco.

### 5. Capturas del portal

- [`screenshots/README.md`](screenshots/README.md)
- Índice de las 10 capturas reales obtenidas el 2026-12-17: `01-resource-group.png`, `02-vm-overview.png`, `03-vnet-subnets.png`, `04-public-subnet.png`, `05-private-subnet.png`, `06-public-nsg.png`, `07-private-nsg.png`, `08-public-route-table.png`, `09-private-route-table.png` y `10-terraform-backend.png`.
- Demuestra: existencia real de RG, VM, VNet/subnets, NSG público y privado, Route Tables, contenedor `tfstate` y blob del State.
- Advertencia: los valores de ID de suscripción y las IP completas se ocultaron o recortaron localmente antes de guardar las imágenes. No se usaron imágenes ilustrativas.

## Comandos y resultados relevantes

```text
terraform fmt -check -recursive infra                  → exit 0
terraform -chdir=infra validate -no-color               → Success! The configuration is valid.
terraform -chdir=infra plan                             → Plan: 7 to add, 0 to change, 0 to destroy.
terraform -chdir=infra apply (plan guardado)            → Apply complete! Resources: 7 added, 0 changed, 0 destroyed.
terraform -chdir=infra state list                       → 14 recursos; 7/7 direcciones esperadas presentes.
az vm get-instance-view                                 → VM running
az network public-ip show voltshare-hito3-pip           → ResourceNotFound (esperado)
az storage blob show ... tfstate                        → leaseState=null, leaseStatus=null
```

## Requisitos oficiales cubiertos

| Requisito de `hitos/hito3.md` | Evidencia |
|---|---|
| Código Terraform modularizado | Código en `infra/` y archivos `.terraform.lock.hcl` |
| Capa de red completa | `hito3-apply-verification.md` |
| Capa de cómputo y Docker | `azure-cli-inventory.md` y `hito3-apply-verification.md` |
| Capa de persistencia | `infra/README.md` (disco del SO y volúmenes de Compose) |
| Backend remoto y secretos aislados | `azure-state-access.md`, `hito3-apply-verification.md`, `.gitignore` |
| Reconciler Pattern | `hito3-reconciler-pattern.md` (fases 2-5; fase 1 pendiente) |

## Evidencias pendientes

1. Salida original del `terraform apply` inicial del estado deseado del Reconciler Pattern.
2. Evidencia de un `terraform destroy` ejecutado con éxito (verificación de apagado).
3. Regeneración del ZIP e incorporación de estas evidencias a `main` mediante PR, cuando se autorice.
4. Enlace de la fila `E. A. HAITAM` en `entregas/entrega3.md` del repositorio del profesor.

## Advertencias

- No se ha ejecutado `terraform destroy`; los recursos siguen activos y la VM está encendida.
- Las capturas se obtuvieron con la sesión autenticada del portal; los valores sensibles se redactaron localmente antes de guardarlas.
- Las evidencias locales nuevas no están en `main` ni en el PR #10; no se han hecho commits ni pushes.
- No se ha regenerado el ZIP de entrega en esta fase.
