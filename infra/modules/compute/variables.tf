variable "resource_group_name" {
  description = "Resource Group de la VM."
  type        = string
}

variable "location" {
  description = "Región de la VM."
  type        = string
}

variable "name_prefix" {
  description = "Prefijo para los nombres de cómputo."
  type        = string
}

variable "vm_size" {
  description = "Tamaño de la VM Linux."
  type        = string
}

variable "admin_username" {
  description = "Usuario administrador sin contraseña."
  type        = string
}

variable "ssh_public_key" {
  description = "Clave SSH pública, marcada como sensible."
  type        = string
  sensitive   = true
}

variable "subnet_id" {
  description = "Subnet donde se conecta el NIC."
  type        = string
}

variable "public_ip_id" {
  description = "ID de la IP pública de la demo, o null."
  type        = string
  nullable    = true
  default     = null
}

variable "tags" {
  description = "Etiquetas comunes."
  type        = map(string)
  default     = {}
}
