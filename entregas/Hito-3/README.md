# Entrega Hito 3 — Infraestructura como Código y Reconciler Pattern

Índice general del Hito 3 de VoltShare. Esta carpeta es un paquete de entrega: no contiene una aplicación ejecutable por sí sola. El código de la aplicación se documenta en el Hito 2 del repositorio.

## Estructura

```text
Hito-3/
├── README.md                       # este índice
├── docs/
│   └── evidence/
│       ├── README.md                  # índice de evidencias
│       ├── hito3-reconciler-pattern.md
│       ├── hito3-apply-verification.md
│       ├── azure-cli-inventory.md
│       ├── azure-state-access.md
│       └── screenshots/
│           ├── README.md              # índice de 10 capturas reales
│           └── *.png                  # capturas de infraestructura
└── infra/
    ├── README.md
    ├── main.tf
    ├── variables.tf
    ├── outputs.tf
    ├── providers.tf
    ├── terraform.tfvars.example
    ├── .terraform.lock.hcl
    ├── bootstrap/
    │   ├── main.tf
    │   ├── variables.tf
    │   ├── outputs.tf
    │   ├── providers.tf
    │   └── .terraform.lock.hcl
    └── modules/
        ├── network/                # main.tf, variables.tf, outputs.tf
        └── compute/                # main.tf, variables.tf, outputs.tf, cloud-init.yaml
```

El archivo `VoltShare-Hito-3.zip` de la carpeta `entregas/` contiene exactamente estos archivos.

## Código Terraform

- Código modular en `infra/`: `main.tf`, `variables.tf`, `outputs.tf` y `providers.tf`, con módulos `network` y `compute`, más un `bootstrap` independiente.
- Backend remoto `azurerm` sobre Azure Blob Storage con bloqueo mediante Blob Lease. El bootstrap crea el Resource Group y la Storage Account; sus estados están separados del despliegue principal.
- Red: la VNet tiene una subnet pública y una subnet privada, cada una con su Route Table y NSG asociados. Los 7 recursos de red pendientes se crearon con `Apply complete! Resources: 7 added, 0 changed, 0 destroyed.` y se verificaron en Azure.
- Cómputo: VM Ubuntu 22.04 con `cloud-init.yaml`, que instala Docker y el plugin de Compose. `create_public_ip` es `false` por defecto.
- Persistencia: disco del sistema operativo y volúmenes nombrados de Compose para `sites.db` y `charging.db`. No hay disco de datos separado.
- Secretos: `terraform.tfvars.example` contiene solo marcadores; `.tfvars`, `.tfstate` y credenciales quedan fuera del repositorio.

La documentación detallada de diseño, costes estimados y limitaciones está en [`infra/README.md`](infra/README.md).

## Evidencias disponibles

- [`docs/evidence/README.md`](docs/evidence/README.md) es el índice general de evidencias, con el estado de versionado, los requisitos cubiertos y las evidencias pendientes.
- [`docs/evidence/hito3-reconciler-pattern.md`](docs/evidence/hito3-reconciler-pattern.md) recoge trazas reales del experimento de deriva sobre la regla `allow-frontend-from-admin` (puerto 8501 → 8502), la detección con `terraform plan` (`Plan: 0 to add, 1 to change, 0 to destroy.`) y la reconciliación con `terraform apply` (`Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`), además de la verificación final con comandos de solo lectura de Azure CLI.
- [`docs/evidence/hito3-apply-verification.md`](docs/evidence/hito3-apply-verification.md) documenta el apply autorizado de los 7 recursos de red y su verificación posterior en Azure y en el State.
- [`docs/evidence/azure-cli-inventory.md`](docs/evidence/azure-cli-inventory.md) y [`docs/evidence/azure-state-access.md`](docs/evidence/azure-state-access.md) contienen inventarios y comprobaciones de acceso del backend.
- Los archivos `.terraform.lock.hcl` fijan las versiones de los proveedores.
- El propio `infra/README.md` documenta la arquitectura y el estado de cada recurso.

Hay dos salidas de `terraform apply` documentadas: la del experimento del Reconciler Pattern (`0 added, 1 changed, 0 destroyed.`) y la del apply autorizado de los 7 recursos de red (`7 added, 0 changed, 0 destroyed.`). No se dispone de la salida original del `apply` inicial del estado deseado del experimento; no se ha inventado.

## Evidencias pendientes

- Capturas de pantalla del portal de Azure: disponibles en [`docs/evidence/screenshots/README.md`](docs/evidence/screenshots/README.md).
- Evidencia de un `terraform destroy` ejecutado con éxito para la verificación de apagado: no se ha ejecutado ni documentado.
- Salida original del `terraform apply` inicial del estado deseado en el experimento del Reconciler Pattern.
- Capturas específicas del experimento de drift: no existen. Las 10 capturas disponibles documentan la infraestructura actual, no el cambio manual ni el plan/apply de reconciliación.

Durante la preparación de esta entrega se ejecutó el `apply` autorizado de los 7 recursos de red, documentado en [`docs/evidence/hito3-apply-verification.md`](docs/evidence/hito3-apply-verification.md). No se ejecutó `terraform destroy` y no se modificaron archivos de `entregas/Hito-1/`.
