# Análisis NIST Cloud Computing — Hito 1

Este documento encuadra VoltShare dentro de los estándares NIST SP 800-145 y SP 500-292. Se centra en el diseño acordado para el proyecto; en este primer hito todavía no hay despliegue cloud.

Referencias: [arquitectura](../architecture/architecture.md), [ADR-001](../architecture/ADR-001-technology-stack.md) y [especificación REST](../api/api-specification.md).

## 1. Planteamiento

VoltShare es una aplicación de recarga compartida. Un sitio tiene una potencia máxima y varios conductores pueden pedir sesiones. La plataforma reparte esa potencia con una regla sencilla.

Para el análisis conviene separar dos cosas:

- **Lo que se diseña ahora:** servicios independientes, API REST y persistencia propia por servicio.
- **Lo que se implementará después:** contenedores, integración continua e infraestructura como código.

Por eso las características cloud se estudian como objetivo de diseño. No las damos por implementadas.

NIST CSF 2.0 se menciona solo como contexto de seguridad. Las referencias exigidas en este hito son SP 800-145 y SP 500-292.

## 2. Características esenciales (SP 800-145)

### 2.1 Autoservicio bajo demanda

Un consumidor obtiene capacidades cuando las necesita, sin intervención manual del proveedor. En VoltShare, el autoservicio se traslada a la aplicación: el operador crea sitios y cargadores, y el conductor registra su vehículo y solicita una sesión desde la interfaz o la API. No hay un administrador que tenga que crear cada petición a mano.

El autoservicio de infraestructura cloud, por ejemplo aprovisionar una instancia desde un portal, queda fuera de este alcance.

### 2.2 Acceso amplio a la red

Las capacidades se consumen por HTTP desde distintos clientes. Aquí la interfaz Streamlit y las llamadas `curl`/`httpx` usan los mismos endpoints REST. En esta fase el acceso es local (`localhost:8001` y `localhost:8002`). Para acercarse al sentido cloud sería necesario publicar los servicios con HTTPS y dominio, y probarlos desde otros dispositivos.

### 2.3 Agrupación de recursos

La potencia de un sitio es el recurso compartido. Varias solicitudes compiten por ella y el planificador comprueba que la suma no supere `maxPowerKw`. Cada servicio guarda sus datos en su propio fichero SQLite. No hay multitenancy real: es una agrupación lógica de un recurso simulado.

### 2.4 Elasticidad rápida

La capacidad disponible cambia cuando se cancela una sesión o cuando el operador modifica `maxPowerKw`; el siguiente horario recalcula la potencia libre. Es elasticidad funcional, no escalado automático de servidores. Añadir réplicas exigiría otra base de datos y un despliegue cloud.

### 2.5 Servicio medido

El resumen de un sitio muestra potencia usada y libre por franja, y qué cargadores están ocupados. Es una medida derivada de las asignaciones del horario, no de medidores reales. La facturación y el *metering* cloud quedan fuera del MVP.

| Característica | Cómo se aborda en VoltShare | Estado en este hito |
| --- | --- | --- |
| Autoservicio | Altas y solicitudes desde API/interfaz | Diseñado |
| Acceso amplio | REST/JSON sobre HTTP | Diseñado, acceso local previsto |
| Agrupación | `maxPowerKw` por sitio | Diseñada |
| Elasticidad | Cancelación y recálculo de horarios | Diseñada |
| Servicio medido | Resumen de potencia usada | Diseñado |

## 3. Actores de la arquitectura de referencia (SP 500-292)

### 3.1 Consumidor

Serían los conductores y los operadores que usan la plataforma desde la interfaz o desde la API. En el MVP son actores simulados, no clientes de un servicio cloud.

### 3.2 Proveedor

La organización que operaría VoltShare sería el proveedor de la aplicación. En este hito el proyecto se ejecuta en local; no hay todavía una decisión de proveedor cloud para el producto.

### 3.3 Intermediario

No está representado. La plataforma podría mostrar varios sitios en una sola interfaz, pero eso es agregación de datos propios, no integración entre proveedores cloud.

### 3.4 Auditor

No hay auditoría independiente. Las pruebas previstas con pytest son verificación interna. Tampoco hay certificaciones ni informes de cumplimiento.

### 3.5 Portador

En local la comunicación ocurre dentro de la red del equipo. No hay un operador de red contratado ni un servicio de transporte externo.

| Actor | Situación en VoltShare |
| --- | --- |
| Consumidor | Conductores y operadores del prototipo. |
| Proveedor | Rol previsto para la organización que operaría la plataforma. |
| Intermediario | No representado. |
| Auditor | No representado. |
| Portador | No representado; comunicación local. |

## 4. Impacto económico

Si VoltShare se ofreciera como SaaS, el pago por uso sustituiría la compra y el mantenimiento de infraestructura por parte de cada operador. La idea es reducir esa inversión inicial y centralizar la gestión de varios sitios.

También hay costes que no desaparecen: mantenimiento del software, soporte a usuarios y energía de los puntos de recarga. Los beneficios esperados no están medidos: no hay usuarios reales ni datos de uso, así que no se puede calcular un retorno de inversión. El proyecto es académico y sirve para analizar la viabilidad, no para demostrar ahorro.

## 5. Relación con el modelo de negocio

El README describe ingresos previstos por suscripción y comisión, y costes de infraestructura cloud. El modelo SaaS encaja con esas ideas. La arquitectura elegida (dos servicios FastAPI, REST/JSON y SQLite por servicio) mantiene separadas las responsabilidades y permitiría migrar cada servicio a cloud más adelante.

Ninguna de estas decisiones añade autenticación, facturación ni hardware real en este hito.

## 6. Conclusión

SP 800-145 y SP 500-292 sirven para revisar el diseño frente a un modelo cloud. VoltShare tiene una propuesta cloud-native clara, pero en este hito es un prototipo local. Las capacidades cloud y la mayoría de los actores se tratan como objetivo de diseño, no como servicios ya desplegados.
