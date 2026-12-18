# El Resource Group lo crea el bootstrap, así que aquí solo se referencia.
data "azurerm_resource_group" "existing" {
  name = var.resource_group_name
}

module "network" {
  source = "./modules/network"

  resource_group_name = data.azurerm_resource_group.existing.name
  location            = var.location
  name_prefix         = var.name_prefix
  authorized_ip       = var.authorized_ip
  create_public_ip    = var.create_public_ip
  tags                = var.tags
}

module "compute" {
  source = "./modules/compute"

  resource_group_name = data.azurerm_resource_group.existing.name
  location            = var.location
  name_prefix         = var.name_prefix
  vm_size             = var.vm_size
  admin_username      = var.admin_username
  ssh_public_key      = var.ssh_public_key
  subnet_id           = module.network.subnet_id
  public_ip_id        = module.network.public_ip_id
  tags                = var.tags
}
