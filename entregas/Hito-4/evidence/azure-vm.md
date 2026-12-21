# Evidencias de Azure y VM — Hito 4

Consultas de solo lectura ejecutadas en la VM `voltshare-hito3-vm` mediante Azure `run-command`.

## Recursos activos

```text
voltsharetfstatee2e        Microsoft.Storage/storageAccounts   belgiumcentral
voltshare-hito3-vnet       Microsoft.Network/virtualNetworks   belgiumcentral
voltshare-hito3-nsg        Microsoft.Network/networkSecurityGroups
voltshare-hito3-nsg-private
voltshare-hito3-nic        Microsoft.Network/networkInterfaces
voltshare-hito3-vm         Microsoft.Compute/virtualMachines
voltshare-hito3-osdisk     Microsoft.Compute/disks
voltshare-hito3-rt-public  Microsoft.Network/routeTables
voltshare-hito3-rt-private
```

VM: `Standard_B2ls_v2`, `VM running`, sin IP pública.

## Contenedores desplegados

```text
voltshare-sites-1     ghcr.io/haitaam/voltshare-sites:sha-1d12e50     Up (healthy)
voltshare-charging-1  ghcr.io/haitaam/voltshare-charging:sha-1d12e50  Up (healthy)
voltshare-frontend-1  ghcr.io/haitaam/voltshare-frontend:sha-1d12e50  Up (healthy)
```

## Volúmenes

```text
voltshare_charging-data
voltshare_sites-data
```

Estaban presentes antes, durante y después del rollback y del despliegue final.

## Healthchecks

```text
GET http://localhost:8001/health         → {"service":"sites","status":"ok"}
GET http://localhost:8002/health         → {"service":"charging","status":"ok"}
GET http://localhost:8501/_stcore/health → ok
```

No se muestran IPs personales, GUIDs ni credenciales. Las salidas están saneadas.
