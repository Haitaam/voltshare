# Despliegue desde GHCR — Hito 4

## Imágenes

Se consumen las tres imágenes publicadas por CI:

```text
ghcr.io/haitaam/voltshare-sites
ghcr.io/haitaam/voltshare-charging
ghcr.io/haitaam/voltshare-frontend
```

La ruta se usa en minúsculas. Se prefiere el tag SHA del commit aprobado; `latest` no es la fuente principal.

Durante la validación se resolvieron tags reales:

```text
sha-70eaf64
sha-9230aaa
sha-1d12e50
```

El estado final verificado en la VM corresponde a `sha-1d12e50`.

## Manifiesto

`compose.deploy.yaml` sobrescribe solo `image` y `pull_policy`, manteniendo servicios, healthchecks, red y volúmenes de `compose.yaml`. Fija `name: voltshare` para conservar los volúmenes `voltshare_sites-data` y `voltshare_charging-data`.

## Procedimiento

1. Login en GHCR con `GITHUB_TOKEN` y `packages: read`.
2. Resolver el tag SHA comprobando `docker manifest inspect` para los tres servicios.
3. `docker compose pull` con el tag resuelto.
4. `docker compose up -d --no-build` para sustituir los tres contenedores.
5. Healthchecks.
6. Si falla, rollback al tag anterior.

No se usa `--remove-orphans`, no se borran volúmenes y no se detienen servicios ajenos.

Resultado real: ver [healthchecks-rollback.md](healthchecks-rollback.md) y [evidencias de GitHub Actions](../evidence/github-actions.md).
