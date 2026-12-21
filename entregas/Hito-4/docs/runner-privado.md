# Runner privado — Hito 4

La VM `voltshare-hito3-vm` no tiene IP pública. El NSG solo permite SSH y 8501 desde una IP autorizada; los puertos internos 8001 y 8002 no están expuestos a Internet.

## Decisión

Se registró un runner self-hosted en la **VM existente** con:

```text
nombre: voltshare-hito4-vm
etiquetas: self-hosted, Linux, X64, hito4
estado: online
```

Motivo: es la alternativa más económica, con coste cero, para una entrega académica. Una VM dedicada en la subnet privada proporcionaría mayor aislamiento, pero añadiría coste y recursos nuevos; no se creó.

## Requisitos comprobados en la VM

- Docker Engine instalado.
- Plugin `docker compose` instalado.
- `curl` disponible.
- Salida HTTPS hacia GitHub y GHCR.
- Sin IP pública ni reglas de red añadidas.

## Riesgo aceptado

El runner comparte host con los contenedores de aplicación y con los volúmenes SQLite. Un workflow comprometido podría acceder al daemon Docker y a esos volúmenes. Se acepta en el entorno académico por coste y simplicidad; para producción se recomienda un runner dedicado.
