# Verificación del apply autorizado de los 7 recursos de red — Hito 3

Fecha: 2026-12-17.

Este archivo recoge los resultados **observados en la consola durante la ejecución autorizada**, no un log original recuperado de disco. No se ha guardado ningún archivo de log crudo. Las salidas se transcriben saneadas: los GUIDs de suscripción y las direcciones IP aparecen como `<GUID-OCULTO>` y `<IP-OCULTA>`.

El único cambio de infraestructura autorizado fue la creación de los 7 recursos de red que faltaban. No se ejecutó `destroy`, `force-unlock` ni ninguna otra modificación.

## 1. Validaciones previas

```text
terraform fmt -check -recursive infra
exit=0

terraform -chdir=infra validate -no-color
Success! The configuration is valid.
exit=0
```

No había procesos Terraform activos antes de empezar. Las variables sensibles (`ARM_SUBSCRIPTION_ID`, `ARM_ACCESS_KEY`, `TF_VAR_admin_username`, `TF_VAR_ssh_public_key` y `TF_VAR_authorized_ip`) se cargaron únicamente en memoria del proceso, sin escribirlas en archivos.

Antes de planificar se comparó el NSG público entre State y Azure:

```text
allow-frontend-from-admin: raw_differences=0, normalized_source_equal=True
allow-ssh-from-admin:      raw_differences=0, normalized_source_equal=True
nsg_state_azure_match=True
public_rule_count=2
```

## 2. Plan guardado y aprobado

```text
Plan: 7 to add, 0 to change, 0 to destroy.
plan_exit=2   (código esperado de -detailed-exitcode cuando hay cambios)
```

Datos relevantes del JSON del plan:

```text
json_changes=7
unexpected=0
missing=0
bad_actions=0
replacements=0
protected_hits=0
json_drift=1
bad_drift_addresses=0
drift_has_change_action=False
errored=False
```

La única entrada de `resource_drift` fue `module.network.azurerm_network_security_group.nsg [update]`. Se aceptó como diferencia transitoria de representación porque el State y Azure coincidían y no existía ninguna acción sobre ese recurso en `resource_changes`. Las 7 acciones autorizadas eran todas `create`.

## 3. Apply

```text
Apply complete! Resources: 7 added, 0 changed, 0 destroyed.
apply_exit=0
```

Recursos creados:

```text
module.network.azurerm_subnet.private
module.network.azurerm_route_table.public
module.network.azurerm_route_table.private
module.network.azurerm_subnet_route_table_association.public
module.network.azurerm_subnet_route_table_association.private
module.network.azurerm_network_security_group.private
module.network.azurerm_subnet_network_security_group_association.private
```

Nombres en Azure confirmados:

```text
voltshare-hito3-private-subnet
voltshare-hito3-rt-public
voltshare-hito3-rt-private
voltshare-hito3-nsg-private
```

## 4. Estado de Terraform tras el apply

`terraform state list` devolvió 14 recursos. Las 7 direcciones esperadas están presentes:

```text
expected_in_state=7/7
```

Los recursos preexistentes (VM, NIC, VNet, subnet pública, NSG público y su asociación) siguen en el State sin cambios.

## 5. Verificación en Azure

| Comprobación | Resultado observado |
|---|---|
| Subnet privada | Existe: `hasNsg=true`, `hasRouteTable=true`, prefijo `<IP-OCULTA>/24` |
| Asociación subnet privada → NSG privado | `true` |
| Asociación subnet privada → Route Table privada | `true` |
| Route Table pública | `Succeeded` |
| Route Table privada | `Succeeded` |
| NSG privado | `Succeeded`; reglas `allow-internal-sites` 8001 y `allow-internal-charging` 8002, `Allow`, `Tcp`, origen `VirtualNetwork` |
| Subnet pública | Existe: `hasNsg=true`, `hasRouteTable=true`, prefijo `<IP-OCULTA>/24` |
| Asociación subnet pública → NSG público | `true` |
| Asociación subnet pública → Route Table pública | `true` |
| VNet | `<IP-OCULTA>/16`, con dos subnets: pública y privada |
| VM | `Succeeded`, `Standard_B2ls_v2`, `belgiumcentral`, `VM running` |
| NIC | `Succeeded`, sin IP pública |
| IP pública de demo | No existe (`ResourceNotFound`, coherente con `create_public_ip=false`) |
| Blob del State | Existe, `contentLength=32875`, `leaseState=null`, `leaseStatus=null` |

El NSG público conserva sus dos reglas `allow-ssh-from-admin` (22) y `allow-frontend-from-admin` (8501), ambas `Allow`, `Tcp`, `Inbound`, con origen limitado a una única IP en `/32` (valor oculto). No se modificaron sus reglas.

No quedó lock retenido en el backend remoto y no había procesos Terraform activos al terminar.

## 6. Capturas

Las capturas reales del portal de Azure están disponibles en [`screenshots/README.md`](screenshots/README.md), incluida la vista de la subnet privada, el NSG privado y las dos Route Tables creadas en este apply.

## 7. Alcance

Esta evidencia cubre únicamente los 7 recursos de red. **No** demuestra el `terraform destroy` exigido para la verificación de apagado, que sigue pendiente.
