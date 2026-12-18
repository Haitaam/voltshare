output "resource_group_name" {
  description = "Resource Group utilizado por el despliegue."
  value       = data.azurerm_resource_group.existing.name
}

output "virtual_machine_name" {
  description = "Nombre de la VM que ejecutará Docker Compose."
  value       = module.compute.virtual_machine_name
}

output "public_ip_address" {
  description = "IP pública de la demostración; null si create_public_ip es false."
  value       = module.network.public_ip_address
}

output "subnet_id" {
  description = "Subnet donde se conecta la VM."
  value       = module.network.subnet_id
}
