output "resource_group_name" {
  description = "Resource Group creado por el bootstrap."
  value       = azurerm_resource_group.bootstrap.name
}

output "storage_account_name" {
  description = "Storage Account a usar en -backend-config."
  value       = azurerm_storage_account.backend.name
}

output "container_name" {
  description = "Container privado del tfstate."
  value       = azurerm_storage_container.backend.name
}

# La clave de acceso NO se muestra como output: se entrega por ARM_ACCESS_KEY.
