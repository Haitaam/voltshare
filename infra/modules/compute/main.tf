resource "azurerm_network_interface" "vm" {
  name                = "${var.name_prefix}-nic"
  resource_group_name = var.resource_group_name
  location            = var.location
  tags                = var.tags

  ip_configuration {
    name                          = "internal"
    subnet_id                     = var.subnet_id
    private_ip_address_allocation = "Dynamic"
    public_ip_address_id          = var.public_ip_id
  }
}

resource "azurerm_linux_virtual_machine" "vm" {
  name                = "${var.name_prefix}-vm"
  resource_group_name = var.resource_group_name
  location            = var.location

  # Zona 2: es la única disponible para esta suscripción en belgiumcentral.
  zone = "2"

  size           = var.vm_size
  admin_username = var.admin_username
  network_interface_ids = [
    azurerm_network_interface.vm.id
  ]

  # Sin contraseña: solo clave SSH pública.
  disable_password_authentication = true

  admin_ssh_key {
    username   = var.admin_username
    public_key = var.ssh_public_key
  }

  # El disco del sistema operativo aloja Docker (/var/lib/docker) y los
  # volúmenes nombrados de Compose con las bases SQLite. No hay disco de datos.
  os_disk {
    name                 = "${var.name_prefix}-osdisk"
    caching              = "ReadWrite"
    storage_account_type = "StandardSSD_LRS"
  }

  # Ubuntu LTS; cloud-init instala Docker Engine y el plugin Compose.
  source_image_reference {
    publisher = "Canonical"
    offer     = "0001-com-ubuntu-server-jammy"
    sku       = "22_04-lts-gen2"
    version   = "latest"
  }

  # El usuario administrador se parametriza; cloud-init no guarda secretos.
  custom_data = base64encode(templatefile("${path.module}/cloud-init.yaml", {
    admin_username = var.admin_username
  }))

  tags = var.tags
}
