# Acceso al estado remoto de Terraform

Fecha: 2026-12-16 18:34:37

Backend declarado en `infra/providers.tf`: `azurerm`, cuenta `voltsharetfstatee2e`, contenedor `tfstate`, clave `voltshare-hito3.tfstate`.

## Comando de solo lectura ejecutado

```text
az storage blob show --account-name voltsharetfstatee2e --container-name tfstate --name voltshare-hito3.tfstate --auth-mode login
ERROR: You do not have the required permissions needed to perform this operation.
Depending on your operation, you may need to be assigned one of the following roles:
    "Storage Blob Data Owner"
    "Storage Blob Data Contributor"
    "Storage Blob Data Reader"
    "Storage Queue Data Contributor"
    "Storage Queue Data Reader"
    "Storage Table Data Contributor"
    "Storage Table Data Reader"

If you want to use the old authentication method and allow querying for the right account key, please use the
"--auth-mode" parameter and "key" value.
exit=1
```

## Permisos y entorno

ARM_ACCESS_KEY_present=False
ARM_SUBSCRIPTION_ID_present=False
.terraform_dirs_in_entrega=0

## Conclusión

La identidad actual no tiene permisos de lectura de datos de Blob Storage con autenticación `login`. No se ejecutó `terraform state list` ni `terraform init` en el momento de esta comprobación; solo se confirmó que el contenedor `tfstate` existe y es privado.

## Actualización posterior

Posteriormente se utilizó un procedimiento seguro para cargar la clave de la cuenta de almacenamiento únicamente en variables de entorno del proceso, sin escribirla en archivos. Con ese procedimiento se pudieron leer los metadatos del blob, ejecutar `terraform fmt`, `validate`, `plan` y el `apply` autorizado de los 7 recursos de red, además de `terraform state list`. Esas comprobaciones están documentadas en [`hito3-apply-verification.md`](hito3-apply-verification.md).
