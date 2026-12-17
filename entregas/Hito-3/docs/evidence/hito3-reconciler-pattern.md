# Evidencia del experimento Reconciler Pattern — Hito 3

## 1. Objetivo

Demostrar que Terraform detecta un cambio manual realizado en Azure sobre un recurso gestionado y lo reconcilia posteriormente con el estado declarado en el código.

## 2. Estado deseado

- Recurso Terraform: `azurerm_network_security_group.nsg` del módulo `network` (`module.network`).
- NSG: `voltshare-hito3-nsg`.
- Regla: `allow-frontend-from-admin`.
- Protocolo y puerto: TCP `8501`.
- Prioridad: `200`.
- Dirección: `Inbound`.
- Acceso: `Allow`.
- Origen: únicamente la IP autorizada del laboratorio, en notación `/32`. El valor real se omite en este documento.
- Declaración: bloque `security_rule` anidado en `infra/modules/network/main.tf` (no es un recurso `azurerm_network_security_rule` independiente).

La regla SSH `allow-ssh-from-admin` (TCP 22, prioridad 100) forma parte del mismo NSG y no fue modificada.

## 3. Drift manual

Se ejecutó una única modificación con Azure CLI sobre el atributo `destination-port-range` de `allow-frontend-from-admin`, cambiando el valor de `8501` a `8502`. No se modificó ninguna otra propiedad de la regla ni la regla SSH, que permaneció en el puerto 22.

Resultados reales:

- Valor inicial comprobado: `destinationPortRange=8501`.
- Tras la modificación: `destinationPortRange=8502`.
- SSH: `destinationPortRange=22`, sin cambios.
- La operación de actualización devolvió código de salida `0`.

Efecto secundario observado: la IP autorizada siguió siendo la misma `/32`, pero Azure CLI la representó en el campo singular `sourceAddressPrefix` y dejó `sourceAddressPrefixes` vacío. Se trata de un cambio de representación del mismo valor, no de una modificación de la IP autorizada ni de una apertura de acceso público.

## 4. Detección

La ejecución de `terraform -chdir=infra plan` reflejó el drift:

```text
Plan: 0 to add, 1 to change, 0 to destroy.
```

Única acción propuesta:

```text
# module.network.azurerm_network_security_group.nsg will be updated in-place
~ resource "azurerm_network_security_group" "nsg"
```

Terraform no propuso reemplazar ni destruir ningún recurso. El diff del atributo `security_rule` mostró:

- Estado real en Azure: `destination_port_range = "8502"`, `source_address_prefix = "<IP-OCULTA>/32"`, `source_address_prefixes = []`.
- Estado deseado en Terraform: `destination_port_range = "8501"`, `source_address_prefixes = ["<IP-OCULTA>/32"]`.

La diferencia de representación entre `source_address_prefix` (singular) y `source_address_prefixes` (plural) apareció junto al cambio de puerto. El valor de la IP `/32` no se modificó en ningún momento; solo cambió el campo en el que Azure lo devolvía.

No aparecieron cambios en la VM, la NIC, la VNet, la subnet, la asociación subnet-NSG, el disco del sistema operativo ni el Storage Account del backend.

## 5. Reconciliación

`terraform -chdir=infra apply` presentó el mismo plan (`0 to add, 1 to change, 0 to destroy`) y se confirmó escribiendo `yes`.

Resultado real:

```text
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
```

Salida parcial real:

```text
module.network.azurerm_network_security_group.nsg: Modifying...
module.network.azurerm_network_security_group.nsg: Modifications complete after 3s
Releasing state lock. This may take a few moments...
```

El backend remoto `azurerm` adquirió y liberó el bloqueo de estado correctamente. No se modificaron otros recursos y no hubo errores ni advertencias.

## 6. Verificación final

Comprobaciones de solo lectura mediante Azure CLI:

- `allow-frontend-from-admin` → `destinationPortRange=8501`.
- Origen → la misma IP autorizada `/32`, representada de nuevo en `sourceAddressPrefixes`; el campo singular `sourceAddressPrefix` quedó vacío.
- `allow-ssh-from-admin` → puerto `22`, sin cambios.
- NSG → `provisioningState=Succeeded`.
- No quedaron procesos Terraform activos tras la operación.

## 7. Conclusión

El ciclo completo demuestra el Reconciler Pattern: el código declara un estado deseado, una modificación manual en Azure produce un drift, `terraform plan` detecta y muestra la diferencia exacta, y `terraform apply` devuelve el recurso al estado declarado sin reemplazarlo ni destruirlo. El experimento se centró en una sola regla del NSG y mantuvo intactos el resto de recursos y la regla SSH.

## 8. Trazabilidad

| Fase | Comando principal | Resultado real |
|---|---|---|
| Estado inicial | `az network nsg rule show -g rg-voltshare-hito3 --nsg-name voltshare-hito3-nsg -n allow-frontend-from-admin` | `destinationPortRange=8501`, `protocol=Tcp`, `priority=200`, `direction=Inbound`, `access=Allow`, origen `/32` |
| Drift manual | `az network nsg rule update -g rg-voltshare-hito3 --nsg-name voltshare-hito3-nsg -n allow-frontend-from-admin --destination-port-range 8502` | Código de salida `0`; Azure devolvió `destinationPortRange=8502` |
| SSH tras el drift | `az network nsg rule show ... -n allow-ssh-from-admin` | `destinationPortRange=22`, sin cambios |
| Detección | `terraform -chdir=infra plan` | `Plan: 0 to add, 1 to change, 0 to destroy`; NSG `will be updated in-place`; sin reemplazos ni destrucciones |
| Reconciliación | `terraform -chdir=infra apply` (confirmado con `yes`) | `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` |
| Verificación | `az network nsg rule show ... -n allow-frontend-from-admin` y `... -n allow-ssh-from-admin` | Frontend `8501`; origen `/32` sin cambios; SSH `22`; NSG `Succeeded` |

Esta evidencia se basa en las salidas de comandos registradas durante el experimento. No se han guardado capturas de pantalla del experimento de drift. Las 10 capturas generales de infraestructura posteriores están indexadas en [`screenshots/README.md`](screenshots/README.md) y ninguna documenta el cambio manual ni el plan/apply de reconciliación.

## 9. Evidencias relacionadas y pendientes

- Índice general de evidencias del Hito 3: [`README.md`](README.md).
- Estado posterior del NSG público y del resto de recursos: [`hito3-apply-verification.md`](hito3-apply-verification.md).
- Capturas del portal: índice de las 10 capturas reales obtenidas en [`screenshots/README.md`](screenshots/README.md). Ninguna corresponde directamente al experimento de drift, porque las imágenes se tomaron después de la reconciliación.
- No se dispone de una salida original del `terraform apply` inicial que estableció el estado deseado antes del drift. No se ha inventado: las fases 2, 3 y 4 sí están documentadas con trazas reales, y la fase 5 con comprobaciones de solo lectura.
- El `apply` de los 7 recursos de red documentado en `hito3-apply-verification.md` es una operación posterior e independiente de este experimento; no sustituye la evidencia del `apply` inicial aquí pendiente.
