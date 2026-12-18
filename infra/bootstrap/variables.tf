variable "location" {
  description = "Región del Resource Group; no controla la ubicación del Storage Account."
  type        = string
  default     = "spaincentral"
}

variable "storage_account_location" {
  description = "Región del Storage Account del backend, permitida por la política de Azure for Students."
  type        = string
  default     = "belgiumcentral"
}

variable "resource_group_name" {
  description = "Resource Group que contendrá la infraestructura y el estado remoto."
  type        = string
  default     = "rg-voltshare-hito3"
}

variable "storage_account_name" {
  description = "Nombre globalmente único del Storage Account del backend; se entrega al aplicar."

  type = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.storage_account_name))
    error_message = "Debe tener entre 3 y 24 caracteres, solo minúsculas y números."
  }
}

variable "container_name" {
  description = "Container privado donde se guarda el tfstate."
  type        = string
  default     = "tfstate"
}

variable "tags" {
  description = "Etiquetas del bootstrap."
  type        = map(string)
  default = {
    project = "voltshare"
    hito    = "hito3"
  }
}
