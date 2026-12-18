output "virtual_machine_name" {
  description = "Nombre de la VM."
  value       = azurerm_linux_virtual_machine.vm.name
}

output "private_ip_address" {
  description = "IP privada de la VM."
  value       = azurerm_network_interface.vm.private_ip_address
}
