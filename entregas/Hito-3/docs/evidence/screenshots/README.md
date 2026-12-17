# Capturas reales del portal de Azure

Fecha de captura: 2026-12-17.

Esta carpeta contiene **10 capturas auténticas** del portal de Azure, obtenidas con la sesión autenticada de `e.haitamelahmar@go.ugr.es` en la suscripción `Azure for Students`. No son imágenes generadas ni reconstrucciones con HTML.

Para proteger la información sensible se aplicó una redacción local sobre las imágenes: los valores de ID de suscripción se ocultaron o se recortaron, el correo de la cuenta no aparece en el contenido capturado y las direcciones IP completas de las subnets se cubrieron con recuadros negros. La configuración de Azure no se modificó en ningún momento.

| Archivo | Contenido | Requisito oficial demostrado |
|---|---|---|
| [`01-resource-group.png`](01-resource-group.png) | Resource Group `rg-voltshare-hito3` y sus recursos (VM, VNet, NSG, NIC, Storage Account, disco, route tables y NSG privado). | Existencia real del Resource Group y de la infraestructura creada. |
| [`02-vm-overview.png`](02-vm-overview.png) | VM `voltshare-hito3-vm`: estado `Running`, tamaño `Standard B2ls v2`, Ubuntu 22.04, zona 2. ID de suscripción oculto. | Capa de cómputo. |
| [`03-vnet-subnets.png`](03-vnet-subnets.png) | VNet `voltshare-hito3-vnet` con `2 subnets`. Rangos IP cubiertos. | Capa de red: VNet y subredes pública/privada. |
| [`04-public-subnet.png`](04-public-subnet.png) | Subnet pública `voltshare-hito3-subnet`, configuración IPv4 y `Subnet ID` oculto. | Configuración de la subred pública. |
| [`05-private-subnet.png`](05-private-subnet.png) | Subnet privada `voltshare-hito3-private-subnet`, configuración IPv4, `Subnet ID` oculto y rangos IP cubiertos. Captura auténtica regenerada para corregir la redacción incompleta anterior. | Configuración de la subred privada creada en el último apply. |
| [`06-public-nsg.png`](06-public-nsg.png) | NSG `voltshare-hito3-nsg`, reglas `allow-ssh-from-admin` y `allow-frontend-from-admin`. | NSG público con mínimo privilegio. |
| [`07-private-nsg.png`](07-private-nsg.png) | NSG `voltshare-hito3-nsg-private`, reglas internas `allow-internal-sites` y `allow-internal-charging`. | NSG privado creado en el último apply. |
| [`08-public-route-table.png`](08-public-route-table.png) | Detalle de la Route Table pública: asociación y sección `Routes`. El recorte excluye el ID de suscripción, pero **no muestra el nombre completo ni rutas concretas**. | Evidencia parcial de la Route Table pública; requiere recaptura manual. |
| [`09-private-route-table.png`](09-private-route-table.png) | Detalle de la Route Table privada: asociación y sección `Routes`. El recorte excluye el ID de suscripción, pero **no muestra el nombre completo ni rutas concretas**. | Evidencia parcial de la Route Table privada; requiere recaptura manual. |
| [`10-terraform-backend.png`](10-terraform-backend.png) | Storage Account `voltsharetfstatee2e`, contenedor privado `tfstate` y el blob único del estado. | Backend remoto del Terraform State. |

## Verificación de archivos

Las 10 imágenes se guardaron correctamente en esta carpeta y se verificaron individualmente. No hay capturas pendientes de este conjunto, pero las capturas 08 y 09 son evidencia parcial y requieren recaptura manual para mostrar el nombre de la Route Table y sus rutas.

No se muestran claves, tokens, contraseñas, GUIDs de suscripción ni direcciones IP completas en las imágenes entregadas. La sesión del portal expiró al intentar recapturar 08 y 09, por lo que no se generaron imágenes nuevas para esas dos vistas.
