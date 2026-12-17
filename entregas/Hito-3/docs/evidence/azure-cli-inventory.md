# Inventario de Azure obtenido con Azure CLI (solo lectura)

Fecha: 2026-12-16 18:32:57
Suscripción activa: Azure for Students (ID omitido).
No se han mostrado secretos, claves, tokens ni IDs de suscripción. En el momento de este inventario no se había capturado el portal, pero posteriormente se obtuvieron 10 capturas reales; índice y detalle en [`screenshots/README.md`](screenshots/README.md).

> **Nota de actualización:** este inventario es anterior al `apply` autorizado de los 7 recursos de red. La subnet privada, las route tables y el NSG privado que aquí aparecen como ausentes fueron creados después. El estado posterior está documentado en [`hito3-apply-verification.md`](hito3-apply-verification.md).

## Recursos verificados

### 1. Resource Group

Comando: ``az group show -n rg-voltshare-hito3``

```text
{
  "location": "spaincentral",
  "name": "rg-voltshare-hito3",
  "provisioningState": "Succeeded"
}
```

### 2. VM y estado

Comando: ``az vm show + get-instance-view``

```text
=== az vm show ===
{
  "location": "belgiumcentral",
  "name": "voltshare-hito3-vm",
  "provisioningState": "Succeeded"
}

=== az vm get-instance-view ===
{
  "name": "voltshare-hito3-vm",
  "powerState": [
    "VM running"
  ]
}
```

### 3. Configuración de la VM: tamaño, SO y disco

Comando: ``az vm show``

```text
{
  "image": {
    "exactVersion": "22.04.202611110",
    "offer": "0001-com-ubuntu-server-jammy",
    "publisher": "Canonical",
    "sku": "22_04-lts-gen2",
    "version": "latest"
  },
  "osDisk": {
    "caching": "ReadWrite",
    "createOption": "FromImage",
    "deleteOption": "Detach",
    "diskSizeGB": 30,
    "managedDisk": {
      "id": "/subscriptions/<ID-SUSCRIPCION-OCULTO>/resourceGroups/rg-voltshare-hito3/providers/Microsoft.Compute/disks/voltshare-hito3-osdisk",
      "resourceGroup": "rg-voltshare-hito3",
      "storageAccountType": "StandardSSD_LRS"
    },
    "name": "voltshare-hito3-osdisk",
    "osType": "Linux",
    "writeAcceleratorEnabled": false
  },
  "size": "Standard_B2ls_v2"
}
```

### 4. Virtual Network

Comando: ``az network vnet show``

```text
{
  "addressSpace": [
    "10.20.0.0/16"
  ],
  "name": "voltshare-hito3-vnet",
  "provisioningState": "Succeeded"
}
```

### 5. Subnet pública

Comando: ``az network vnet subnet show``

```text
{
  "defaultOutboundAccess": true,
  "hasNsg": true,
  "name": "voltshare-hito3-subnet",
  "prefix": "10.20.1.0/24",
  "provisioningState": "Succeeded"
}
```

### 6. NSG público

Comando: ``az network nsg show``

```text
{
  "name": "voltshare-hito3-nsg",
  "provisioningState": "Succeeded"
}
```

### 7. Reglas SSH 22 y frontend 8501 (sin IP de origen)

Comando: ``az network nsg rule show``

```text
=== allow-ssh-from-admin ===
{
  "access": "Allow",
  "direction": "Inbound",
  "name": "allow-ssh-from-admin",
  "port": "22",
  "priority": 100,
  "protocol": "Tcp",
  "provisioningState": "Succeeded"
}

=== allow-frontend-from-admin ===
{
  "access": "Allow",
  "direction": "Inbound",
  "name": "allow-frontend-from-admin",
  "port": "8501",
  "priority": 200,
  "protocol": "Tcp",
  "provisioningState": "Succeeded"
}
```

### 8. NIC sin IP pública

Comando: ``az network nic show``

```text
{
  "hasPublicIp": false,
  "name": "voltshare-hito3-nic",
  "provisioningState": "Succeeded"
}
```

### 9. Storage Account del backend

Comando: ``az storage account show``

```text
{
  "allowBlobPublicAccess": false,
  "location": "belgiumcentral",
  "minimumTlsVersion": "TLS1_2",
  "name": "voltsharetfstatee2e",
  "provisioningState": "Succeeded",
  "publicNetworkAccess": "Enabled",
  "sku": "Standard_LRS"
}
```

### 10. Contenedor privado tfstate

Comando: ``az storage container show``

```text
{
  "name": "tfstate",
  "publicAccess": null
}
```

## Recursos declarados pero no encontrados en Azure

Consultas de solo lectura que devolvieron NotFound/ResourceNotFound:

### Subnet privada

Comando: ``az network vnet subnet show ... -n voltshare-hito3-private-subnet``

```text
az : ERROR: (NotFound) Resource /children//subscriptions/<ID-SUSCRIPCION-OCULTO>/resourceGroups/RG-VOLTSHA
RE-HITO3/providers/Microsoft.Network/virtualNetworks/VOLTSHARE-HITO3-VNET/subnets/VOLTSHARE-HITO3-PRIVATE-SUBNET not
found.
At C:\Users\ASUS\AppData\Local\Temp\opencode\hito3-evidence.ps1:61 char:99
+ ... subnet"; r=(az network vnet subnet show -g $rg --vnet-name 'voltshare ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (ERROR: (NotFoun...BNET not found.:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError

Code: NotFound
Message: Resource /children//subscriptions/<ID-SUSCRIPCION-OCULTO>/resourceGroups/RG-VOLTSHARE-HITO3/provi
ders/Microsoft.Network/virtualNetworks/VOLTSHARE-HITO3-VNET/subnets/VOLTSHARE-HITO3-PRIVATE-SUBNET not found.
```

### Route table pública

Comando: ``az network route-table show -n voltshare-hito3-rt-public``

```text
az : ERROR: (ResourceNotFound) The Resource 'Microsoft.Network/routeTables/voltshare-hito3-rt-public' under resource
group 'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
At C:\Users\ASUS\AppData\Local\Temp\opencode\hito3-evidence.ps1:62 char:96
+ ... public"; r=(az network route-table show -g $rg -n 'voltshare-hito3-rt ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (ERROR: (Resourc...urceNotFoundFix:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError

Code: ResourceNotFound
Message: The Resource 'Microsoft.Network/routeTables/voltshare-hito3-rt-public' under resource group
'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
```

### Route table privada

Comando: ``az network route-table show -n voltshare-hito3-rt-private``

```text
az : ERROR: (ResourceNotFound) The Resource 'Microsoft.Network/routeTables/voltshare-hito3-rt-private' under resource
group 'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
At C:\Users\ASUS\AppData\Local\Temp\opencode\hito3-evidence.ps1:63 char:96
+ ... rivate"; r=(az network route-table show -g $rg -n 'voltshare-hito3-rt ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (ERROR: (Resourc...urceNotFoundFix:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError

Code: ResourceNotFound
Message: The Resource 'Microsoft.Network/routeTables/voltshare-hito3-rt-private' under resource group
'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
```

### NSG privado

Comando: ``az network nsg show -n voltshare-hito3-nsg-private``

```text
az : ERROR: (ResourceNotFound) The Resource 'Microsoft.Network/networkSecurityGroups/voltshare-hito3-nsg-private'
under resource group 'rg-voltshare-hito3' was not found. For more details please go to
https://aka.ms/ARMResourceNotFoundFix
At C:\Users\ASUS\AppData\Local\Temp\opencode\hito3-evidence.ps1:64 char:81
+ ... rivate"; r=(az network nsg show -g $rg -n 'voltshare-hito3-nsg-privat ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (ERROR: (Resourc...urceNotFoundFix:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError

Code: ResourceNotFound
Message: The Resource 'Microsoft.Network/networkSecurityGroups/voltshare-hito3-nsg-private' under resource group
'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
```

### IP pública de demo

Comando: ``az network public-ip show -n voltshare-hito3-pip``

```text
az : ERROR: (ResourceNotFound) The Resource 'Microsoft.Network/publicIPAddresses/voltshare-hito3-pip' under resource
group 'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
At C:\Users\ASUS\AppData\Local\Temp\opencode\hito3-evidence.ps1:65 char:87
+ ... o3-pip"; r=(az network public-ip show -g $rg -n 'voltshare-hito3-pip' ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (ERROR: (Resourc...urceNotFoundFix:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError

Code: ResourceNotFound
Message: The Resource 'Microsoft.Network/publicIPAddresses/voltshare-hito3-pip' under resource group
'rg-voltshare-hito3' was not found. For more details please go to https://aka.ms/ARMResourceNotFoundFix
```
