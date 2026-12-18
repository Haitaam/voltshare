# Evidencia documental de residencia de datos y RGPD — Hito 4

Este documento recoge hechos verificables del repositorio. **No afirma cumplimiento legal completo**: la regionalización europea es una condición necesaria, no suficiente.

## Regiones configuradas

| Elemento | Región | Fuente |
|---|---|---|
| Resource Group `rg-voltshare-hito3` | `spaincentral` (España, UE) | `infra/bootstrap/variables.tf`, `infra/README.md` |
| VM `voltshare-hito3-vm` | `belgiumcentral` (Bélgica, UE) | `infra/variables.tf`, `infra/modules/compute/main.tf` |
| Storage Account `voltsharetfstatee2e` | `belgiumcentral` (Bélgica, UE) | `infra/bootstrap/variables.tf`, `infra/README.md` |
| Contenedor privado `tfstate` | Dentro de esa cuenta, Bélgica | `infra/bootstrap/main.tf` |
| Datos SQLite en la VM | Disco OS de la VM, Bélgica | `infra/modules/compute/main.tf`, `infra/README.md` |

## Datos procesados

| Servicio | Datos | Observación |
|---|---|---|
| `sites` | Sitios, `maxPowerKw`, cargadores | Datos simulados de configuración. |
| `charging` | `driverId` simulado, solicitudes, horarios, sesiones y resúmenes | No hay datos personales reales. |
| `frontend` | Ningún dato propio | Cliente de los dos servicios anteriores. |

El State remoto contiene metadatos de infraestructura; no puede publicarse porque puede incluir información sensible del entorno.

## Medidas técnicas documentadas

- Sin IP pública en la VM (`create_public_ip = false`).
- NSG público: solo 22 y 8501 desde una única IP `/32`.
- Puertos internos 8001 y 8002 restringidos a `VirtualNetwork` en el NSG privado.
- Storage Account con `TLS1_2`, `allow_nested_items_to_be_public = false`, contenedor privado, versionado y soft delete de 7 días.
- Clave SSH pública como único mecanismo de acceso a la VM.
- Secretos fuera de Git: `.env`, `*.tfvars`, `*.tfstate`, `.terraform/` excluidos por `.gitignore`.
- Sin autenticación real, pagos ni integraciones externas en el MVP.

## Responsabilidad compartida

Azure gestiona la infraestructura física, la red del proveedor y la disponibilidad de los servicios cloud contratados. El proyecto gestiona la configuración de la VM, las reglas de red, las imágenes desplegadas, los volúmenes SQLite, las copias y el control de acceso.

## Limitaciones pendientes

- No existe una evaluación de impacto en protección de datos.
- No hay registro formal de tratamientos ni política de retención.
- No hay cifrado en reposo adicional para los ficheros SQLite más allá del disco gestionado de Azure.
- No se ha verificado contractualmente el cumplimiento del proveedor más allá de la selección de región europea.

Conclusión: existe **residencia europea documentada**, pero no puede afirmarse cumplimiento RGPD completo sin las evaluaciones y políticas anteriores.
