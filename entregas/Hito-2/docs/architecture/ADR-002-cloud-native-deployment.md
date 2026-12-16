# ADR-002: Empaquetado y despliegue local cloud native

- **Estado:** Aceptada e **implementada**. Existen los Dockerfiles de los tres componentes, `compose.yaml`, `.env.example`, el workflow `ci.yml` y el código de los dos servicios y del frontend.
- **Fecha:** 2026-11-29
- **Hito:** Hito 2
- **Relacionado:** [ADR-001](ADR-001-technology-stack.md), [arquitectura del MVP](architecture.md), [especificación REST](../api/api-specification.md)

## 1. Contexto y problema

La [ADR-001](ADR-001-technology-stack.md) definió para Hito 1 un entorno de desarrollo sin Docker obligatorio: dos procesos Uvicorn locales con SQLite y ejecución directa desde un entorno virtual. Esa decisión era adecuada para diseñar y validar el MVP en un portátil de 8 GB de RAM.

Los requisitos del Hito 2 exigen ahora empaquetar cada microservicio en una imagen de producción, orquestar el entorno local con un mínimo de tres contenedores, mantener la persistencia en volúmenes, automatizar la validación con GitHub Actions y publicar las imágenes en GitHub Container Registry (GHCR).

El problema es adoptar todo eso **sin cambiar la arquitectura acordada**: siguen siendo dos microservicios (`sites` y `charging`), con REST/JSON y una base de datos SQLite por servicio. Esta ADR decide cómo se empaqueta y ejecuta ese sistema; no añade funcionalidad de negocio ni modifica los contratos REST.

## 2. Decisiones adoptadas

| # | Decisión | Alcance |
| --- | --- | --- |
| D1 | Mantener los dos microservicios `sites` y `charging` definidos en Hito 1. | Sin cambios de responsabilidades ni de propiedad de datos. |
| D2 | Usar **Docker y Docker Compose** como entorno obligatorio del proyecto. | Sustituye la parte de ADR-001 que decía «sin Docker obligatorio». |
| D3 | Añadir la **interfaz Streamlit** como tercer contenedor. | Cliente de las dos APIs; no es un microservicio nuevo. |
| D4 | Cada microservicio usa su propio fichero SQLite y su propio **volumen persistente**. | `sites.db` y `charging.db`, sin compartir almacenamiento. |
| D5 | Comunicación entre contenedores por **REST/JSON sobre una red interna Docker**. | Mismo contrato de la especificación de API; sin API Gateway ni broker. |
| D6 | Publicar imágenes en **GHCR solo desde `push` a `main`**, con tags de SHA del commit y `latest`. | En `pull_request`: lint, pruebas y build, sin publicación. |
| D7 | Desarrollar un MVP sencillo y progresivo que cubra las 8 User Stories existentes. | Sin nuevas historias ni funcionalidades avanzadas. |

Estas decisiones se han materializado: los Dockerfiles son multi-stage y ejecutan con usuario no root, `compose.yaml` define los tres contenedores, `.env.example` recoge la configuración y `ci.yml` implementa validación, build y publicación en GHCR.

## 3. Justificación de Streamlit como tercer contenedor

El requisito del Hito 2 pide un clúster local de al menos tres contenedores. La arquitectura de Hito 1 contemplaba ya la interfaz Streamlit como cliente opcional de los dos roles (operador y conductor), así que es la forma natural de llegar a tres contenedores:

- **No inventa un servicio**: Streamlit solo consume las APIs existentes; no posee datos ni añade endpoints.
- **No cambia la arquitectura**: los dos microservicios y sus responsabilidades se mantienen intactos.
- **Encaja con el stack**: Python, el mismo lenguaje que los servicios, sin introducir otra tecnología de frontend.
- **Es ligera**: apropiada para un portátil con 8 GB de RAM, al igual que el resto del MVP.
- **Hace visible el sistema**: permite demostrar los flujos de las US sin llamar a las APIs a mano.

Se descartó añadir un contenedor de base de datos porque SQLite es un fichero, no un servidor: ese contenedor no aportaría nada y añadiría una dependencia innecesaria. La interfaz es cliente, no infraestructura.

## 4. Persistencia SQLite con volúmenes independientes

Cada microservicio seguirá siendo el único dueño de su dato (regla ya definida en `architecture.md`, sección 5):

| Servicio | Fichero | Volumen | Configuración implementada |
| --- | --- | --- | --- |
| `sites` | `sites.db` | `sites-data` | `DATABASE_PATH=/data/sites.db` |
| `charging` | `charging.db` | `charging-data` | `DATABASE_PATH=/data/charging.db` |

Reglas derivadas:

- Cada base de datos vive en su **named volume** independiente, de modo que reiniciar o recrear un contenedor no pierde los datos y un servicio nunca ve el fichero del otro.
- La ruta del fichero se configura por entorno con `DATABASE_PATH` en cada servicio, de modo que la imagen no depende de rutas rígidas del host.
- El directorio de datos debe ser escribible por el usuario no root con el que se ejecutará cada imagen.
- Los ficheros `*.db` siguen ignorados por Git; los volúmenes son datos locales, no artefactos del repositorio.
- Los datos son simulados. No se migra a PostgreSQL ni a otro gestor: no aportaría valor para el MVP y consumiría más recursos.

Limitación aceptada: SQLite no admite escrituras concurrentes ni varias réplicas, por lo que el entorno sigue siendo una demostración local de un solo usuario.

## 5. Comunicación interna entre contenedores

La red Docker interna sustituye a `localhost` del entorno Hito 1, pero **no cambia el contrato REST**:

- Los contenedores se comunican por HTTP/JSON a través de una red interna de Compose, usando los nombres de servicio como hostnames (por ejemplo `http://sites:8001`).
- `SITES_SERVICE_URL` sigue siendo la variable que configura la URL base que usa `charging`; en contenedores apunta al nombre del servicio (`http://sites:8001`) y en ejecución local a `http://localhost:8001`.
- Streamlit llama a ambos servicios desde el navegador o desde el contenedor según el despliegue; en cualquier caso, solo con las rutas ya documentadas.
- Solo se publican en el host los puertos necesarios para la demo; el resto de la comunicación permanece dentro de la red interna.
- Se mantiene el comportamiento acordado si `sites` no responde: `charging` devuelve `503 SITES_UNAVAILABLE` y no modifica datos. No se introducen reintentos, caché ni circuit breakers.

Quedan fuera, como en Hito 1: API Gateway, bus de eventos, Redis, service mesh y Kubernetes.

## 6. Estrategia de publicación en GHCR

| Evento | Acciones | Publicación |
| --- | --- | --- |
| `pull_request` a `main` | linters de Python y Dockerfiles, pruebas unitarias y de integración, build de imágenes | **No se publica** |
| `push` a `main` | las mismas validaciones y builds | **Sí se publica** en GHCR |

Decisiones concretas:

- Las imágenes se publican con un tag basado en el **SHA del commit** y con el tag `latest` cuando el cambio está en `main`. No se inventan versiones semánticas mientras no haya releases.
- Los Dockerfiles, `compose.yaml`, `.env.example` y el workflow ya están en el repositorio; esta ADR solo registró la decisión.
- El job de publicación usa el permiso `packages: write` y el token `GITHUB_TOKEN` del flujo; no hay credenciales en el repositorio.
- Publicar solo desde `push` a `main` evita que un PR (en especial si viniera de un fork) pueda escribir en el registro del proyecto.

El workflow implementa Ruff, Hadolint, pytest, build de las tres imágenes y publicación condicional en GHCR.

## 7. Consecuencias y limitaciones

- ADR-001 sigue siendo válida para lenguaje, framework, persistencia y comunicación. **Solo queda sustituida su decisión de «sin Docker obligatorio»**, que pasa a ser obligatoria en Hito 2 según esta ADR.
- Streamlit pasa de ser una interfaz opcional en Hito 1 a formar parte del entorno local del Hito 2; sigue siendo un cliente, no un microservicio.
- El entorno seguirá siendo **local**: usar Docker Compose no convierte el proyecto en un despliegue cloud ni demuestra por sí solo las características NIST analizadas en Hito 1.
- La limitación de RAM del portátil obliga a mantener imágenes pequeñas y a no añadir contenedores innecesarios.
- El código de los dos servicios, sus Dockerfiles multi-stage con usuario no root, `compose.yaml`, `.env.example` y el workflow de CI están implementados y referenciados desde el [README principal](../../README.md) y [services/README.md](../../services/README.md).
- No se modifica ningún endpoint, cuerpo JSON ni código de estado de la especificación de API existente.

## 8. Diagrama previsto de contenedores

```mermaid
flowchart TB
    subgraph Docker["Red interna Docker Compose"]
        UI[Streamlit - cliente]
        Sites[Sites Service - FastAPI]
        Charging[Charging Service - FastAPI]
        UI -- "REST / JSON" --> Sites
        UI -- "REST / JSON" --> Charging
        Charging -- "REST / JSON<br/>SITES_SERVICE_URL" --> Sites
    end

    Sites --> V1[("volumen sites-data<br/>sites.db")]
    Charging --> V2[("volumen charging-data<br/>charging.db")]
```

El diagrama representa la arquitectura local implementada con Docker Compose; no describe el despliegue académico en Azure del Hito 3, que se documenta en el README de infraestructura de esa entrega.
