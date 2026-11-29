# ADR-001: Stack tecnológico inicial

- **Estado:** Aceptada
- **Fecha:** 2026-11-29
- **Hito:** Hito 1
- **Relacionado:** issues [#1](https://github.com/Haitaam/voltshare/issues/1) a [#8](https://github.com/Haitaam/voltshare/issues/8)

## Contexto

VoltShare es un proyecto de Máster (Cloud Computing), no una plataforma de producción. El portátil de desarrollo tiene 8 GB de RAM y la primera versión usa datos simulados: no hay cargadores ni vehículos reales.

Las historias de usuario actuales cubren la gestión de sitios y cargadores (#1, #2), el registro de vehículos (#3), las solicitudes de recarga (#4), la generación del horario (#5), el límite de potencia (#6) y la monitorización desde ambos roles (#7, #8). No piden facturación, notificaciones ni autenticación real.

Necesitamos al menos dos componentes independientes con persistencia, que se comuniquen por REST, con herramientas gratuitas y fáciles de ejecutar en local.

## Decisión

Dos servicios pequeños e independientes, cada uno con su propia base de datos SQLite, comunicados por REST/JSON.

| Componente | Responsabilidad | Historias |
| --- | --- | --- |
| `sites` | Sitios y cargadores; es dueño de `maxPowerKw` | #1, #2 |
| `charging` | Vehículos, solicitudes, horario, sesiones y monitorización | #3 – #8 |

Cuando se genera un horario (US-05), `charging` llama por REST a `sites` para obtener los cargadores y el límite de potencia (US-06). No hay bus de eventos: una llamada HTTP síncrona es suficiente para dos servicios.

## Tecnologías seleccionadas

| Capa | Tecnología |
| --- | --- |
| Lenguaje | Python 3.11 o superior |
| Backend | FastAPI + Uvicorn |
| Validación | Pydantic (incluido en FastAPI) |
| Persistencia | SQLite, un fichero `.db` por servicio |
| Comunicación entre servicios | REST/JSON sobre HTTP, cliente `httpx` |
| Pruebas | `pytest` + `TestClient` de FastAPI |
| Frontend | Streamlit, opcional para la demo |
| Desarrollo local | `venv`, dos procesos Uvicorn en puertos distintos y variables de entorno |

## Por qué estas tecnologías

- **FastAPI** es ligero, arranca rápido y genera la documentación OpenAPI automáticamente. Eso da contratos REST documentados sin trabajo extra. Pydantic cubre de forma natural reglas como `maxPowerKw > 0` o la matrícula única.
- **SQLite** no necesita servidor ni contenedor: es un fichero local. Encaja con 8 GB de RAM y con datos simulados. Un fichero por servicio mantiene la propiedad de los datos.
- **`httpx`** sirve tanto para las llamadas entre servicios como para las pruebas (`TestClient` ya lo usa), así que no hace falta otra librería.
- **`pytest`** es simple y suficiente para las pruebas del planificador y del límite de potencia.
- **Streamlit** permite mostrar los dos roles con pocas líneas, sin montar una aplicación de página única.
- **Sin Docker obligatorio**: dos comandos `uvicorn` bastan para arrancar el MVP y se evita el consumo de memoria de Docker Desktop. Docker Compose puede añadirse más adelante si hace falta.

## Alternativas consideradas

| Alternativa | Motivo por el que se descarta |
| --- | --- |
| Node.js + Express | También es ligero, pero la validación y el contrato OpenAPI quedan más manuales. |
| Java + Spring Boot | Demasiado pesado para 8 GB y arranque lento para un proyecto de curso. |
| Django REST Framework | Más completo de lo que necesitan ocho historias sencillas. |
| Go + Gin | Eficiente, pero más código y menos familiar para la demo. |
| PostgreSQL o MySQL en contenedor | Más RAM y configuración sin beneficio para datos simulados. |
| MongoDB | No aporta nada para entidades simples con relaciones 1:N. |
| Kafka o RabbitMQ | Un broker es innecesario para dos servicios; REST cubre el caso. |
| Kubernetes, service mesh, API Gateway | Infraestructura desproporcionada para el Hito 1. |
| React o Vue | Demasiado trabajo de frontend para el MVP. |

## Desventajas y limitaciones

- SQLite no es adecuado para escritura concurrente ni para varias instancias; es suficiente para una demo local con un usuario.
- REST síncrono: si `sites` no responde, `charging` no puede generar el horario. Aceptable en este alcance.
- No hay autenticación real: el conductor es simulado, como indica US-03.
- Los dos servicios corren en el mismo portátil; no es un despliegue distribuido real.
- Streamlit es una interfaz básica, no una aplicación completa.
- Los ficheros `.db` se generan en local y no se versionan.
- El catálogo amplio de servicios de `services/README.md` sigue siendo una propuesta futura. Esta ADR limita el Hito 1 a los dos componentes anteriores; no añade servicios ni funcionalidades nuevas.

## Consecuencias

Los siguientes pasos son documentar los contratos REST en `docs/api/` y preparar la estructura de los dos servicios. Esta ADR no incluye código de aplicación ni instalación de dependencias.
