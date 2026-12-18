# Proveedor oficial de Azure. Versión fijada con un rango estable y explícito.
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  # Backend remoto preparado para Azure Blob Storage.
  # El resource_group_name, storage_account_name y container_name se pasan
  # con -backend-config tras aplicar el bootstrap; la clave se entrega por
  # la variable de entorno ARM_ACCESS_KEY (nunca en este archivo).
  backend "azurerm" {
    key = "voltshare-hito3.tfstate"
  }
}

provider "azurerm" {
  features {}
  # La suscripción se toma de ARM_SUBSCRIPTION_ID o de la sesión de az login.
}
