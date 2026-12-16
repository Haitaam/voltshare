variable "resource_group_name" {
  description = "Resource Group donde se crea la red."
  type        = string
}

variable "location" {
  description = "Región de la red."
  type        = string
}

variable "name_prefix" {
  description = "Prefijo para los nombres de recursos de red."
  type        = string
}

variable "public_subnet_cidr" {
  description = "CIDR de la subnet pública; conserva el valor actual de la subnet de aplicación."
  type        = string
  default     = "10.20.1.0/24"
}

variable "private_subnet_cidr" {
  description = "CIDR de la subnet privada, preparada para componentes internos futuros."
  type        = string
  default     = "10.20.2.0/24"
}

variable "authorized_ip" {
  description = "CIDR único autorizado para SSH y para el frontend 8501."
  type        = string
}

variable "create_public_ip" {
  description = "Crear IP pública para la demo; tiene coste asociado."
  type        = bool
}

variable "tags" {
  description = "Etiquetas comunes."
  type        = map(string)
  default     = {}
}
