# RGPD y residencia de datos — Hito 4

## Regiones

| Recurso | Región | Jurisdicción |
|---|---|---|
| Resource Group `rg-voltshare-hito3` | `spaincentral` | Unión Europea |
| VM `voltshare-hito3-vm` | `belgiumcentral`, zona 2 | Unión Europea |
| Storage Account `voltsharetfstatee2e` | `belgiumcentral` | Unión Europea |
| Container `tfstate` | Dentro de esa cuenta | Unión Europea |
| SQLite `sites.db`/`charging.db` | Disco OS de la VM en Bélgica | Unión Europea |

La selección explícita de regiones europeas está en `infra/variables.tf`, `infra/bootstrap/variables.tf` y `infra/README.md` del repositorio.

## Datos tratados

- `sites`: sitios, `maxPowerKw` y cargadores, simulados.
- `charging`: `driverId` simulado, solicitudes, horarios, sesiones y resúmenes.
- `frontend`: no posee datos; es cliente de los anteriores.
- Terraform State: metadatos de infraestructura; no se publica.

## Protección y acceso

- VM sin IP pública.
- NSG con SSH y 8501 desde una única IP `/32`; 8001/8002 no expuestos.
- Acceso SSH solo por clave pública.
- Storage Account con `TLS1_2`, container privado, versionado y soft delete de 7 días.
- Secretos en GitHub Secrets; archivos `.env`, `*.tfvars`, `*.tfstate` y `.terraform/` excluidos por Git.
- Runner sin IP pública adicional.

## Responsabilidad compartida

Azure gestiona la infraestructura física, la red del proveedor y la disponibilidad de los servicios cloud contratados. El proyecto gestiona la configuración de la VM, reglas de red, imágenes desplegadas, volúmenes SQLite, copias y control de acceso.

## Limitación

La residencia europea está documentada, pero **no se afirma cumplimiento RGPD completo**. Faltan, entre otros, evaluación de impacto, registro formal de tratamientos, política de retención y revisión contractual del proveedor.
