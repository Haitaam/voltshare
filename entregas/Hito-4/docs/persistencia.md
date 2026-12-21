# Persistencia de datos — Hito 4

Los servicios `sites` y `charging` usan SQLite:

```text
DATABASE_PATH=/data/sites.db
DATABASE_PATH=/data/charging.db
```

`/data` son volúmenes nombrados de Compose:

```text
sites-data    → voltshare_sites-data
charging-data → voltshare_charging-data
```

En la VM esos volúmenes viven bajo `/var/lib/docker/volumes/...`, en el disco del sistema operativo `StandardSSD_LRS` de `voltshare-hito3-vm`.

## Comportamiento verificado

- Los volúmenes sobreviven a la recreación de contenedores durante los despliegues y el rollback.
- Los volúmenes estaban presentes antes, durante y después de la prueba de rollback.
- No se ha ejecutado `docker compose down -v` ni borrado volúmenes.

## Limitación

No hay disco de datos independiente ni base de datos gestionada. Si se elimina o recrea la VM o su disco OS, los volúmenes y las bases SQLite se pierden. Esta limitación está documentada en el Hito 3 y se mantiene en Hito 4 para no sobreingenierizar la infraestructura académica.

El CD no modifica esta decisión: conserva los volúmenes y sustituye solo las imágenes de los contenedores.
