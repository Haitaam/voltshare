# Infraestructura VoltShare en Azure (Hito 3)

Terraform modular y de bajo coste para desplegar VoltShare en Azure for Students.

- **Región principal:** `belgiumcentral`, **zona 2** (única disponible para esta suscripción en los SKU B).
- **VM:** `Standard_B2ls_v2` (2 vCPU, 4 GB), Ubuntu 22.04-LTS, autenticación solo por clave SSH.
- **Resource Group:** `rg-voltshare-hito3`, creado por el bootstrap en `spaincentral`.
- **Backend remoto:** Storage Account `voltsharetfstatee2e` en `belgiumcentral`, container privado `tfstate`, clave `voltshare-hito3.tfstate`.
- **Sin disco de datos:** Docker y SQLite viven en el disco del sistema operativo.
- **IP pública desactivada por defecto** (`create_public_ip = false`).

## Estructura

```text
infra/
├── bootstrap/            # Resource Group + Storage Account del backend
├── modules/
│   ├── network/          # VNet, subnets pública/privada, route tables, NSG e IP opcional
│   └── compute/          # VM Linux, NIC y cloud-init con Docker
│       └── cloud-init.yaml
├── main.tf
├── variables.tf
├── outputs.tf
├── providers.tf
├── terraform.tfvars.example
└── README.md
```

El Resource Group lo crea el **bootstrap**; el despliegue principal solo lo referencia para no tener dos dueños del mismo recurso. Los estados del bootstrap y del despliegue principal están separados.

## Requisitos previos

- Terraform `>= 1.5.0`.
- Azure CLI autenticado en la suscripción `Azure for Students`.
- Proveedores registrados: `Microsoft.Compute`, `Microsoft.Network`, `Microsoft.Storage`, `Microsoft.Resources`.
- Clave SSH pública del laboratorio y la IP desde la que se conectará el estudiante, **en notación CIDR** (por ejemplo `<tu-ip>/32`; una IP suelta no es válida).
- Variables sensibles fuera de Git: `ARM_SUBSCRIPTION_ID`, `ARM_ACCESS_KEY`, `TF_VAR_ssh_public_key`, `TF_VAR_authorized_ip`.

## 1. Bootstrap del backend

El estado remoto necesita almacenamiento existente antes de inicializar el despliegue principal:

```powershell
terraform -chdir=infra/bootstrap init
terraform -chdir=infra/bootstrap apply -var="storage_account_name=voltsharetfstatee2e"
```

El bootstrap crea:

- `rg-voltshare-hito3` en `spaincentral`.
- Storage Account `voltsharetfstatee2e` en `belgiumcentral`: estándar, LRS, `TLS1_2`, versionado de blobs y **soft delete de 7 días**.
- Container privado `tfstate` (sin acceso público).

El estado del bootstrap queda en local (`infra/bootstrap/terraform.tfstate`) y **no debe versionarse**. Hacer una copia segura fuera del repositorio tras cada `apply`:

```powershell
Copy-Item infra/bootstrap/terraform.tfstate C:\Users\<usuario>\Documents\backup-voltshare\terraform-bootstrap.tfstate
```

La clave de acceso no se muestra como output: se obtiene con el comando oficial de Azure y se exporta como `ARM_ACCESS_KEY` sin escribirla en archivos.

## 2. Backend remoto del despliegue principal

El bloque `backend "azurerm"` define solo la clave del estado. El resto se entrega por `-backend-config`:

```powershell
$env:ARM_SUBSCRIPTION_ID = "<subscription-id>"
$env:ARM_ACCESS_KEY = "<clave-obtenida-del-storage>"
$env:TF_VAR_ssh_public_key = "<contenido-de-clave-publica>"
$env:TF_VAR_authorized_ip = "<tu-ip>/32"

terraform -chdir=infra init `
  -backend-config="resource_group_name=rg-voltshare-hito3" `
  -backend-config="storage_account_name=voltsharetfstatee2e" `
  -backend-config="container_name=tfstate"
```

El bloqueo se hace con **Blob Lease** sobre el objeto de estado, propiedad del backend `azurerm`; no se ha modificado. El versionado y el soft delete permiten recuperar el estado si se sobrescribe o borra por error.

## 3. Red: Public Subnet, Private Subnet, Route Tables y NSG

La VNet `10.20.0.0/16` declara dos subnets, pero en el despliegue actual solo está aplicada la pública. La subnet privada, las route tables y el NSG privado están **declarados en Terraform y pendientes de `apply`**: el último `terraform plan` mostró `Plan: 7 to add, 0 to change, 0 to destroy.`

| Subnet | CIDR | Salida a Internet | Situación real |
|---|---|---|---|
| Public Subnet (`azurerm_subnet.app`, `voltshare-hito3-subnet`) | `10.20.1.0/24` | Implícita (`default_outbound_access_enabled = true`) | Aplicada: la VM y su NIC |
| Private Subnet (`azurerm_subnet.private`) | `10.20.2.0/24` | Desactivada (`default_outbound_access_enabled = false`) | Declarada, pendiente de `apply`; sin servicios |

- **Route Tables:** están declaradas `azurerm_route_table.public` y `azurerm_route_table.private`, con sus asociaciones `azurerm_subnet_route_table_association`, y **pendientes de aplicar**. Ninguna define rutas personalizadas: se conservan las **rutas del sistema de Azure**. La tabla pública mantiene la ruta por defecto a Internet; la privada solo alcanza la VNet.
- **NSG público:** se mantiene `voltshare-hito3-nsg` con SSH 22/TCP y Streamlit 8501/TCP desde la única IP autorizada `/32`. Los puertos 8001 y 8002 siguen sin regla de entrada desde Internet.
- **NSG privado:** declarado como `voltshare-hito3-nsg-private`, pendiente de `apply`; permitirá únicamente tráfico entrante desde `VirtualNetwork` a 8001/TCP y 8002/TCP. Las reglas por defecto deniegan cualquier acceso desde Internet.
- **Entrada desde Internet:** solo existe si se activa explícitamente `create_public_ip = true`; con el valor por defecto `false` no hay IP pública y, por tanto, acceso entrante.
- **Salida de la VM:** se apoya en el acceso saliente implícito de Azure en la Public Subnet. No se crea NAT Gateway: su coste (~32,85 USD/mes + 0,045 USD/GB) no se justifica en este proyecto. La IP de salida es gestionada por Microsoft y puede cambiar; si se necesitara una IP de salida estable habría que revisar esta decisión.
- **Sin separación física de capas:** los tres contenedores (Sites, Charging y Streamlit) continúan ejecutándose en la misma VM. La subdivisión es de red, no de aplicación: la Private Subnet está declarada, no aplicada, y no aloja servicios.

Coste adicional de estos recursos, una vez aplicados: **0 USD/mes** (subnets, route tables, asociaciones y NSG no tienen cargo). Solo la IP pública opcional añade ~3,65 USD/mes cuando está activa.

## 4. Flujo de apply

```powershell
terraform -chdir=infra plan
# Revisar y aprobar el plan
terraform -chdir=infra apply
```

No ejecutar `apply` sin revisar el plan. Ningún archivo `.tfvars`, `.tfstate` ni credencial debe subirse a Git.

## 5. Cómputo, Docker y persistencia SQLite

La arquitectura simplificada tiene **un solo disco**: el disco del sistema operativo (`StandardSSD_LRS`, ~30 GiB).

1. `cloud-init.yaml` instala Docker Engine y el plugin `docker-compose-plugin` desde el repositorio oficial de Docker para Ubuntu 22.04 (`jammy`).
2. Se habilita el servicio con `systemctl enable --now docker` y se añade al usuario administrador al grupo `docker`.
3. Docker usa su ruta por defecto, `/var/lib/docker`, en el disco del SO. No hay `/data`, discos gestionados adicionales ni extensión CustomScript.
4. `compose.yaml` **conserva los volúmenes nombrados** `sites-data` y `charging-data`, montados en `/data` dentro de los contenedores.
5. Las rutas de las bases de datos **no se han cambiado**: `DATABASE_PATH=/data/sites.db` y `DATABASE_PATH=/data/charging.db`. Esos `/data` son volúmenes de Compose, no un disco montado en el host.

Por tanto, `sites.db` y `charging.db` quedan bajo `/var/lib/docker/volumes/...` en el disco del SO y sobreviven a recreaciones de contenedores, reinicios y desasignaciones de la VM.

### Limitaciones

- Sistema operativo, imágenes y datos comparten disco: riesgo de llenarlo; no hay separación de IO.
- El disco del SO se crea implícitamente con los valores por defecto del proveedor, por lo que **ya no se aplica** la política `DenyAll`/acceso público deshabilitado que tenía el antiguo disco de datos.
- Si se elimina la VM o se recrea su disco del SO, los volúmenes y las SQLite se pierden: hacer una copia antes de cualquier `destroy`.
- El disco del SO **sigue generando coste** aunque la VM esté desasignada.

## 6. IP pública para la demostración

`create_public_ip` sigue existiendo y su implementación es condicional (`count = var.create_public_ip ? 1 : 0`). El valor por defecto es **`false`** para no pagar ni exponer la IP fuera de la presentación. El NSG y sus reglas (SSH 22 y Streamlit 8501, ambas desde `authorized_ip`) **no se han eliminado**.

Para activarla durante la demo:

```powershell
terraform -chdir=infra apply -var="create_public_ip=true"
# La IP queda en el output public_ip_address
```

Para desactivarla al terminar:

```powershell
terraform -chdir=infra apply -var="create_public_ip=false"
```

Con `create_public_ip = false` no hay acceso entrante desde Internet: la misma IP sirve para SSH y Streamlit solo cuando está activa. Para desplegar la aplicación en la VM puede activarse temporalmente y desactivarse después. Los puertos 8001 y 8002 **nunca** se exponen; si hace falta Swagger, se usa túnel SSH.

## 7. Experimento del Reconciler Pattern

1. **Estado deseado:** tras `apply`, guardar la salida y una captura del NSG en el portal.
2. **Drift:** modificar manualmente una regla del NSG (por ejemplo, cambiar el puerto 8501 por otro), sin tocar el código.
3. **Observación:** ejecutar `terraform plan` y documentar la diferencia exacta entre código y estado real.
4. **Reconciliación:** ejecutar `terraform apply` y documentar cómo Terraform devuelve el recurso a lo declarado.

El NSG se conserva expresamente para este experimento. Las trazas reales de comandos están documentadas en [`docs/evidence/hito3-reconciler-pattern.md`](../docs/evidence/hito3-reconciler-pattern.md); no se guardaron capturas de pantalla.

## 8. Despliegue de la aplicación en la VM

1. Copiar `compose.yaml`, `services/` y `.env.example` a `/opt/voltshare` (cloud-init ya creó ese directorio e instaló Docker).
2. Crear `.env` en la VM con los valores del laboratorio (nunca en Git).
3. Ejecutar `docker compose up -d`.
4. Activar la IP pública según la sección 6 y acceder a `http://<ip-publica>:8501` desde la IP autorizada.
5. Desactivar la IP pública al terminar la sesión.

## 9. Costes estimados (referencia, no factura garantizada)

Precios públicos consultados en **Azure Retail Prices API** para `belgiumcentral`, consumo Linux PAYG, USD:

| Concepto | Precio verificado | Referencia mensual (730 h) |
|---|---:|---:|
| `Standard_B2ls_v2` | 0,048 USD/h | 35,04 USD |
| Disco OS StandardSSD_LRS E4 | 2,40 USD/mes (+ medidor «Disk Mount» ~0,34 USD/mes) | ~2,74 USD |
| IP pública Standard estática | 0,005 USD/h | 3,65 USD |
| Storage Account del backend | sin cargo fijo; datos ~0,018–0,024 USD/GB·mes | < 0,01 USD |
| VNet, subnets pública y privada, route tables, asociaciones, NSG, NIC | sin cargo | 0 USD |

Escenarios orientativos para 30 días (8 h/día = 240 h de cómputo):

| Escenario | Con IP pública | Sin IP pública |
|---|---:|---:|
| VM 24/7 | ~41,44 USD/mes | ~37,79 USD/mes |
| VM 8 h/día, desasignada el resto | ~17,92 USD/mes | ~14,27 USD/mes |
| VM desasignada todo el mes | ~6,40 USD/mes | ~2,75 USD/mes |

Son **estimaciones con precios de lista**, no una factura: pueden variar por oferta, conversión de divisa, tráfico de salida por encima de la franquicia gratuita o cambios de tarifa. Para reducir coste: usar la VM solo en horas de laboratorio, desasignarla después y mantener `create_public_ip = false` fuera de la demo. No ejecutar `destroy` sin autorización.

## 10. Seguridad y secretos

- Sin contraseña en la VM: solo clave SSH pública.
- NSG con mínimo privilegio: 22 y 8501 desde una única IP en CIDR; 8001/8002 no expuestos a Internet.
- NSG de la subnet privada: solo 8001/8002 desde `VirtualNetwork`; sin acceso entrante desde Internet.
- Container de estado privado con versionado y soft delete.
- `.gitignore` excluye `.terraform/`, `*.tfstate*`, `*.tfvars`, credenciales y mantiene `*.tfvars.example`.

## 11. Integración con el CD del Hito 4

El pipeline de Hito 4 no modifica esta infraestructura: ejecuta `terraform plan -detailed-exitcode` contra el backend remoto descrito aquí y bloquea el despliegue si detecta drift. La decisión completa está en [`docs/architecture/ADR-003-continuous-delivery.md`](../docs/architecture/ADR-003-continuous-delivery.md) y el procedimiento operativo en [`docs/deployment/README.md`](../docs/deployment/README.md).

El acceso al State remoto en GitHub Actions usa `ARM_ACCESS_KEY` como secreto; el provider Azure usa OIDC. No se añade IP pública ni se abren reglas de red para el despliegue: el runner debe estar dentro de la VNet. Ver [`docs/evidence/hito4-rgpd.md`](../docs/evidence/hito4-rgpd.md) para la residencia europea de los recursos y los datos.
