terraform {
  required_version = ">= 1.5.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  # El bootstrap mantiene su estado en local y no se versiona.
  # Se aplica primero para crear el almacenamiento del backend principal.
}

provider "azurerm" {
  features {}
}
