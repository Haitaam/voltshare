# Healthchecks y rollback — Hito 4

## Healthchecks

Tras el despliegue se comprueban:

```text
http://localhost:8001/health
http://localhost:8002/health
http://localhost:8501/_stcore/health
```

Resultado real en la VM:

```text
{"service":"sites","status":"ok"}
{"service":"charging","status":"ok"}
ok
```

Los tres contenedores estaban `Up (healthy)` con las imágenes del tag `sha-1d12e50`.

## Rollback verificado

Prueba controlada:

1. Estado inicial: tag `sha-9230aaa`, tres contenedores healthy.
2. Se ejecutó el script con `IMAGE_TAG=sha-70eaf64`:
   - los tres contenedores se recrearon con ese tag;
   - los healthchecks pasaron;
   - `.hito4-current-tag` quedó en `sha-70eaf64`.
3. Se restauró `IMAGE_TAG=sha-9230aaa`:
   - los tres contenedores volvieron al tag aprobado;
   - los healthchecks pasaron de nuevo.
4. El CD final desplegó `sha-1d12e50` y volvió a pasar los healthchecks.

Durante toda la prueba los volúmenes `voltshare_sites-data` y `voltshare_charging-data` permanecieron presentes. No se borraron datos SQLite.

## Alcance

Es una actualización inmutable en una sola VM. No hay alta disponibilidad ni balanceo entre réplicas; se sustituyen contenedores con verificación de salud, no se afirma tolerancia a fallos.
