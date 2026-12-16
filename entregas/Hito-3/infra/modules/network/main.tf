resource "azurerm_virtual_network" "vnet" {
  name                = "${var.name_prefix}-vnet"
  resource_group_name = var.resource_group_name
  location            = var.location
  address_space       = ["10.20.0.0/16"]
  tags                = var.tags
}

# Public Subnet: se conserva el recurso azurerm_subnet.app original (nombre y CIDR).
resource "azurerm_subnet" "app" {
  name                            = "${var.name_prefix}-subnet"
  resource_group_name             = var.resource_group_name
  virtual_network_name            = azurerm_virtual_network.vnet.name
  address_prefixes                = [var.public_subnet_cidr]
  default_outbound_access_enabled = true
}

# Private Subnet: sin salida a Internet; preparada para componentes internos futuros.
resource "azurerm_subnet" "private" {
  name                            = "${var.name_prefix}-private-subnet"
  resource_group_name             = var.resource_group_name
  virtual_network_name            = azurerm_virtual_network.vnet.name
  address_prefixes                = [var.private_subnet_cidr]
  default_outbound_access_enabled = false
}

# Route Tables sin rutas personalizadas: se mantienen las rutas del sistema de Azure.
resource "azurerm_route_table" "public" {
  name                = "${var.name_prefix}-rt-public"
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

resource "azurerm_route_table" "private" {
  name                = "${var.name_prefix}-rt-private"
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags
}

resource "azurerm_subnet_route_table_association" "public" {
  subnet_id      = azurerm_subnet.app.id
  route_table_id = azurerm_route_table.public.id
}

resource "azurerm_subnet_route_table_association" "private" {
  subnet_id      = azurerm_subnet.private.id
  route_table_id = azurerm_route_table.private.id
}

# Mínimo privilegio: solo SSH y el puerto de Streamlit desde la IP autorizada.
# Los puertos 8001 y 8002 NO se exponen a Internet: se usarán por SSH tunnel.
resource "azurerm_network_security_group" "nsg" {
  name                = "${var.name_prefix}-nsg"
  resource_group_name = var.resource_group_name
  location            = var.location
  tags                = var.tags

  security_rule {
    name                       = "allow-ssh-from-admin"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "22"
    source_address_prefixes    = [var.authorized_ip]
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "allow-frontend-from-admin"
    priority                   = 200
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "8501"
    source_address_prefixes    = [var.authorized_ip]
    destination_address_prefix = "*"
  }
}

resource "azurerm_subnet_network_security_group_association" "app" {
  subnet_id                 = azurerm_subnet.app.id
  network_security_group_id = azurerm_network_security_group.nsg.id
}

# NSG de la subnet privada: solo tráfico interno desde VirtualNetwork a 8001/8002.
# Las reglas por defecto deniegan cualquier acceso entrante desde Internet.
resource "azurerm_network_security_group" "private" {
  name                = "${var.name_prefix}-nsg-private"
  resource_group_name = var.resource_group_name
  location            = var.location
  tags                = var.tags

  security_rule {
    name                       = "allow-internal-sites"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "8001"
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "VirtualNetwork"
  }

  security_rule {
    name                       = "allow-internal-charging"
    priority                   = 110
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "8002"
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "VirtualNetwork"
  }
}

resource "azurerm_subnet_network_security_group_association" "private" {
  subnet_id                 = azurerm_subnet.private.id
  network_security_group_id = azurerm_network_security_group.private.id
}

# IP estándar: se usa solo durante la demostración y tiene coste asociado.
resource "azurerm_public_ip" "demo" {
  count               = var.create_public_ip ? 1 : 0
  name                = "${var.name_prefix}-pip"
  resource_group_name = var.resource_group_name
  location            = var.location
  allocation_method   = "Static"
  sku                 = "Standard"
  tags                = var.tags
}
