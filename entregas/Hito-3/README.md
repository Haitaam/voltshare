# Entrega Hito 3 — Infraestructura como Código y Reconciler Pattern

Índice general del Hito 3 de VoltShare. Esta carpeta es un paquete de entrega: no contiene una aplicación ejecutable por sí sola. El código de la aplicación se documenta en el Hito 2 del repositorio.

## Estructura

```text
Hito-3/
├── README.md                       # este índice
├── docs/
│   └── evidence/
│       └── hito3-reconciler-pattern.md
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
- Red: la VNet declara una subnet pública (aplicada) y una subnet privada con sus route tables y NSG privado **declarados pero no aplicados**. El último plan registró `Plan: 7 to add, 0 to change, 0 to destroy.`
- Cómputo: VM Ubuntu 22.04 con `cloud-init.yaml`, que instala Docker y el plugin de Compose. `create_public_ip` es `false` por defecto.
- Persistencia: disco del sistema operativo y volúmenes nombrados de Compose para `sites.db` y `charging.db`. No hay disco de datos separado.
- Secretos: `terraform.tfvars.example` contiene solo marcadores; `.tfvars`, `.tfstate` y credenciales quedan fuera del repositorio.

La documentación detallada de diseño, costes estimados y limitaciones está en [`infra/README.md`](infra/README.md).

## Evidencias disponibles

- [`docs/evidence/hito3-reconciler-pattern.md`](docs/evidence/hito3-reconciler-pattern.md) recoge trazas reales del experimento de deriva sobre la regla `allow-frontend-from-admin` (puerto 8501 → 8502), la detección con `terraform plan` (`Plan: 0 to add, 1 to change, 0 to destroy.`) y la reconciliación con `terraform apply` (`Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`), además de la verificación final con comandos de solo lectura de Azure CLI.
- Los archivos `.terraform.lock.hcl` fijan las versiones de los proveedores.
- El propio `infra/README.md` documenta la arquitectura y el estado de cada recurso.

La única salida de `terraform apply` disponible corresponde a la fase de reconciliación del experimento y está reproducida en ese archivo de evidencia. No hay evidencia de un `apply` que haya creado la subnet privada, las route tables ni el NSG privado.

## Evidencias pendientes

- Capturas de pantalla del portal de Azure exigidas por los requisitos del hito: no se han guardado.
- Evidencia de un `terraform destroy` ejecutado con éxito para la verificación de apagado: no se ha ejecutado ni documentado.
- Evidencia de aplicación de los recursos de red declarados como pendientes.
- Formato exacto de `README.md` con capturas y trazas solicitado por la asignatura: este índice y el archivo de evidencia cubren las trazas, pero no las capturas.

Durante la preparación de esta entrega no se han ejecutado operaciones en Azure, ni `terraform apply`, ni `terraform destroy`. No se han modificado archivos de `entregas/Hito-1/`.
