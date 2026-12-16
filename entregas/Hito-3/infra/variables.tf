variable "location" {
  description = "Región de Azure donde se despliega la infraestructura."
  type        = string
  default     = "belgiumcentral"
}

variable "resource_group_name" {
  description = "Resource Group creado por el bootstrap y reutilizado por el despliegue principal."
  type        = string
  default     = "rg-voltshare-hito3"
}

variable "name_prefix" {
  description = "Prefijo para los nombres de los recursos de VoltShare."
  type        = string
  default     = "voltshare-hito3"
}

variable "vm_size" {
  description = "Tamaño de la VM Linux de bajo coste; se despliega en la zona 2 de belgiumcentral."
  type        = string
  default     = "Standard_B2ls_v2"
}

variable "admin_username" {
  description = "Usuario administrador de la VM (sin contraseña, solo clave SSH)."
  type        = string
}

variable "ssh_public_key" {
  description = "Clave SSH pública del laboratorio. Se proporciona por variable de entorno o tfvars no versionado."
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.ssh_public_key) > 20
    error_message = "La clave SSH pública parece vacía o demasiado corta."
  }
}

variable "authorized_ip" {
  description = "Única IP autorizada para SSH y para el puerto 8501, en notación CIDR."
  type        = string

  validation {
    condition     = can(cidrhost(var.authorized_ip, 0))
    error_message = "Debe estar en notación CIDR (por ejemplo <tu-ip>/32)."
  }
}

variable "create_public_ip" {
  description = "Crear IP pública solo durante la demostración (coste adicional). Por defecto false: sin acceso entrante desde Internet."
  type        = bool
  default     = false
}

variable "tags" {
  description = "Etiquetas comunes para identificar recursos y controlar costes."
  type        = map(string)
  default = {
    project = "voltshare"
    hito    = "hito3"
  }
}
