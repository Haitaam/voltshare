output "subnet_id" {
  description = "ID de la subnet de aplicación (Public Subnet); la usa el módulo compute."
  value       = azurerm_subnet.app.id
}

output "public_subnet_id" {
  description = "ID de la Public Subnet."
  value       = azurerm_subnet.app.id
}

output "private_subnet_id" {
  description = "ID de la Private Subnet, sin recursos todavía."
  value       = azurerm_subnet.private.id
}

output "public_ip_id" {
  description = "ID de la IP pública, o null si no se crea."
  value       = var.create_public_ip ? azurerm_public_ip.demo[0].id : null
}

output "public_ip_address" {
  description = "Dirección IP pública de la demo, o null."
  value       = var.create_public_ip ? azurerm_public_ip.demo[0].ip_address : null
}
