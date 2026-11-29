# Análisis NIST Cloud Computing (Hito 1)

- **Estado:** análisis académico del diseño objetivo. No describe funcionalidades implementadas.
- **Referencias obligatorias:** NIST SP 800-145, *The NIST Definition of Cloud Computing*, y NIST SP 500-292, *NIST Cloud Computing Reference Architecture*.
- **Relacionado:** [arquitectura](../architecture/architecture.md), [ADR-001](../architecture/ADR-001-technology-stack.md), [especificación de la API](../api/api-specification.md), issues [#1](https://github.com/Haitaam/voltshare/issues/1) a [#8](https://github.com/Haitaam/voltshare/issues/8).

## 1. Contexto y alcance

En este momento VoltShare es un **prototipo local**: dos servicios FastAPI que se ejecutan en el portátil del estudiante, cada uno con su propia base de datos SQLite, y datos de recarga simulados. No hay despliegue en un proveedor cloud, no hay usuarios reales y todavía no hay código de aplicación implementado.

Por eso conviene distinguir dos cosas durante todo el análisis:

- **Diseño objetivo cloud-native:** cómo se quiere que VoltShare use la nube en el futuro.
- **Prototipo actual:** lo que existe hoy, que es local y sirve para validar las ideas del Hito 1.

Ejecutar los servicios en `localhost` no demuestra por sí solo las características de cloud computing. Este documento analiza cómo las soportaría el diseño, qué está previsto para el MVP y qué exigiría un despliegue cloud posterior. Ninguna capacidad se presenta como ya implementada.

NIST CSF 2.0 puede consultarse como contexto complementario de seguridad, pero **no sustituye** a SP 800-145 ni a SP 500-292, que son las referencias exigidas en este Hito 1.

## 2. Características esenciales (NIST SP 800-145)

### 2.1 On-demand self-service (autoservicio bajo demanda)

**Significado.** El consumidor puede obtener capacidades computacionales de forma automática, cuando las necesita, sin pedirle intervención manual al proveedor del servicio.

**Cómo podría soportarlo VoltShare.** A nivel de aplicación, un operador podría crear un sitio y registrar cargadores (US-01, US-02), y un conductor podría registrar su vehículo y enviar una solicitud (US-03, US-04) usando la API REST, sin esperar a que nadie lo haga a mano.

**MVP frente a futuro.** En el MVP está previsto el autoservicio *funcional* de la aplicación mediante los endpoints documentados, que todavía no están implementados. El autoservicio *de infraestructura cloud* —por ejemplo, que un operador aprovisione su propia instancia desde un portal— no está en el alcance: requeriría un proveedor cloud, control de acceso y nuevos componentes.

**Estado actual:** no implementado; solo contratos planificados en `docs/api/`.

### 2.2 Broad network access (acceso amplio a la red)

**Significado.** Las capacidades están disponibles a través de la red y se acceden con mecanismos estándar, como HTTP, desde distintos tipos de cliente.

**Cómo podría soportarlo VoltShare.** Los contratos usan REST/JSON sobre HTTP. El cliente puede ser la interfaz Streamlit opcional, `curl` o `httpx`, y los dos roles (operador y conductor) acceden a los mismos servicios (US-01 a US-08).

**MVP frente a futuro.** En el MVP el acceso es por red local (`http://localhost:8001` y `http://localhost:8002`), así que se usa el patrón de acceso estándar pero no hay acceso público. Para cumplir la característica en un sentido cloud completo haría falta desplegar los servicios con HTTPS, un dominio y control de acceso, y probar clientes reales desde otros dispositivos.

**Estado actual:** contratos definidos y acceso solo local; no implementado ni expuesto en la nube.

### 2.3 Resource pooling (agrupación de recursos)

**Significado.** El proveedor agrupa recursos para servir a varios consumidores. La asignación se hace según la demanda y el consumidor normalmente no sabe ni controla dónde están exactamente esos recursos.

**Cómo podría soportarlo VoltShare.** La potencia eléctrica de un sitio es un recurso limitado compartido entre las solicitudes de varios conductores. El planificador reparte esa capacidad y comprueba que la suma no supere `maxPowerKw` (US-05, US-06). Es una agrupación de un recurso físico simulado, gestionada por la aplicación.

**MVP frente a futuro.** En el MVP hay agrupación *lógica de potencia por sitio*, con un límite que configura el operador. Cada servicio guarda sus datos en su propio fichero SQLite, pero no hay agrupación de infraestructura cloud ni multitenancy real. El pooling de infraestructura exigiría bases de datos gestionadas, aislamiento por organización y un despliegue compartido.

**Estado actual:** el reparto de potencia está planificado, no implementado; el pooling de infraestructura no existe en el prototipo.

### 2.4 Rapid elasticity (elasticidad rápida)

**Significado.** Las capacidades pueden asignarse y liberarse rápidamente, a veces de forma automática, para adaptarse a cambios de demanda.

**Cómo podría soportarlo VoltShare.** A nivel funcional, al cancelar una sesión se libera la potencia reservada (US-07) y al cambiar el límite del sitio (US-01) el siguiente horario usa el valor nuevo (US-06). Es elasticidad de la capacidad de recarga del sitio, no de los servidores.

**MVP frente a futuro.** En el MVP está previsto el recálculo de potencia libre y la regeneración de horarios, sin implementar todavía. La elasticidad de infraestructura —por ejemplo, añadir réplicas de los servicios en horas punta— requiere un despliegue cloud con escalado automático y una base de datos que lo soporte; SQLite no lo permite por sí solo.

**Estado actual:** no implementado; no hay escalado automático de ningún tipo.

### 2.5 Measured service (servicio medido)

**Significado.** El uso de los recursos se monitoriza, se controla y se informa de él, de forma transparente para proveedor y consumidor.

**Cómo podría soportarlo VoltShare.** El resumen del sitio muestra potencia usada y libre por franja y qué cargadores están ocupados (US-08), y cada sesión tiene un estado visible para el conductor (US-07).

**MVP frente a futuro.** En el MVP la medición es funcional y se basa en datos simulados: se calcula a partir de las asignaciones del horario, no de medidores reales. Está planificada, pero no implementada. La facturación y el *metering* de recursos cloud quedan fuera del MVP; en una fase futura podrían añadirse informes de uso por organización.

**Estado actual:** no implementado; sin métricas de plataforma ni datos reales de consumo.

### Resumen de las cinco características

| Característica | Qué se prevé en el MVP | Qué exigiría el entorno cloud | Estado actual |
| --- | --- | --- | --- |
| Autoservicio bajo demanda | Crear sitios, vehículos y solicitudes por API | Portal y aprovisionamiento automático de instancias | Planificado, no implementado |
| Acceso amplio a la red | REST/JSON sobre HTTP en `localhost` | HTTPS, dominio y acceso desde cualquier dispositivo | Contratos definidos, sin despliegue |
| Agrupación de recursos | Reparto de potencia por sitio | Infraestructura compartida y multitenancy | Planificado, no implementado |
| Elasticidad rápida | Liberar potencia al cancelar y regenerar horarios | Escalado automático de servicios y datos | Planificado, no implementado |
| Servicio medido | Resumen de potencia usada y libre | Métricas cloud e informes de uso | Planificado, no implementado |

## 3. Actores de la arquitectura de referencia (NIST SP 500-292)

### 3.1 Cloud Consumer (consumidor de cloud)

**Rol.** Persona u organización que utiliza los servicios ofrecidos por un proveedor cloud.

**Relación con VoltShare.** Serían los conductores y los operadores de sitios que usan la plataforma a través de la API o de la interfaz Streamlit (US-01 a US-08). En el MVP son actores del prototipo local, no consumidores de un servicio cloud desplegado. Como consumidores objetivo del diseño, sí están representados en los User Stories.

### 3.2 Cloud Provider (proveedor de cloud)

**Rol.** Entidad que posee u opera la infraestructura y pone los servicios a disposición de los consumidores.

**Relación con VoltShare.** La organización que operara VoltShare sería el proveedor de la aplicación. Hoy **no hay proveedor cloud**: los servicios se ejecutan en el portátil del estudiante y no se ha elegido ningún proveedor de infraestructura (AWS, Azure, GCP u otro). Este papel existe solo como objetivo de diseño, no en el prototipo actual.

### 3.3 Cloud Broker (intermediario de cloud)

**Rol.** Intermediario que agrega, integra o personaliza servicios de varios proveedores para ofrecerlos a los consumidores.

**Relación con VoltShare.** **VoltShare no implementa ni representa este actor.** La plataforma podría llegar a mostrar varios sitios u operadores en una sola interfaz, pero eso es agregación de datos de la propia aplicación, no un broker cloud en el sentido de NIST: no hay servicios de múltiples proveedores cloud integrados. Queda fuera del MVP y, si se considera en el futuro, debería decidirse con una nueva ADR.

### 3.4 Cloud Auditor (auditor de cloud)

**Rol.** Tercero independiente que evalúa la seguridad, los controles, el cumplimiento y el desempeño del servicio.

**Relación con VoltShare.** **No hay auditor ni evaluación independiente.** Las pruebas previstas con pytest son verificación interna del código, no una auditoría cloud. No hay certificaciones ni informes de cumplimiento. Un auditor podría aparecer solo cuando el sistema se despliegue y se someta a revisión externa.

### 3.5 Cloud Carrier (portador de cloud)

**Rol.** Proveedor de conectividad que transporta los datos entre el consumidor y el proveedor del servicio.

**Relación con VoltShare.** En el MVP la comunicación ocurre en la red local del portátil (`localhost`), sin ningún operador de red contratado ni servicio de transporte externo. **VoltShare no implementa este actor.** En un despliegue futuro, el carrier sería el proveedor de conectividad o de nube que sirva las peticiones HTTP.

### Resumen de actores

| Actor SP 500-292 | Situación en VoltShare |
| --- | --- |
| Cloud Consumer | Representado por conductores y operadores en los US; hoy es un prototipo local. |
| Cloud Provider | Rol objetivo: la organización que operaría la plataforma; hoy no hay proveedor cloud. |
| Cloud Broker | No implementado ni representado; fuera del MVP. |
| Cloud Auditor | No implementado ni representado; sin auditoría independiente. |
| Cloud Carrier | No implementado; hoy solo hay conectividad local. |

## 4. Impacto económico (análisis breve)

La elección de un modelo SaaS —la plataforma ofrecida como servicio por suscripción— tendría un impacto económico distinto al de que cada organización compre y mantenga su propia infraestructura.

- **Menor inversión inicial.** No haría falta comprar servidores, almacenamiento ni equipos de refrigeración para alojar el software. En el MVP ni siquiera hay coste de infraestructura cloud, porque todo corre en un portátil ya existente; el coste real hasta ahora es el tiempo de desarrollo.
- **De inversión a gasto operativo.** En lugar de un desembolso inicial grande (CapEx), se pasaría a una suscripción o pago por uso recurrente (OpEx). Esa suscripción cubriría computación, almacenamiento y soporte del proveedor. Hoy no hay precios, facturación ni cálculo de costes implementados: la facturación está fuera del MVP.
- **Costes operativos que no desaparecen.** Seguiría habiendo costes de mantenimiento del software, soporte a usuarios, energía de los puntos de recarga y posiblemente transferencia de datos. La nube reduce unas tareas, pero no elimina todas.
- **Beneficios esperados para organizaciones con sitios compartidos.** Una plataforma centralizada podría evitar que cada operador desarrolle su propio sistema, facilitar la gestión de varios sitios desde un mismo lugar y aprovechar mejor la potencia limitada gracias al horario compartido (US-05, US-06). También podría reducir la necesidad de personal de TI propio.
- **Limitaciones.** Estos beneficios son **esperados, no medidos**. No hay usuarios reales, ni despliegue cloud, ni datos de uso, por lo que no se puede calcular un retorno de inversión ni afirmar que habrá ahorro. Este trabajo es un MVP académico y sirve para analizar la viabilidad, no para demostrar resultados económicos.

## 5. Coherencia con el modelo de negocio y la arquitectura

El análisis encaja con lo ya decidido en el repositorio:

- El modelo de negocio del README contempla ingresos por suscripción y comisión, y costes de infraestructura cloud. La entrega SaaS es el marco natural para esas ideas.
- La arquitectura acordada (dos servicios FastAPI, REST/JSON y SQLite por servicio) es suficiente para el prototipo local y deja una separación clara que permitiría migrar cada servicio a un entorno cloud más adelante.
- Ninguna de estas decisiones añade servicios, facturación, autenticación ni integración con hardware real, que siguen fuera del alcance del Hito 1.

## 6. Conclusión

SP 800-145 y SP 500-292 sirven para revisar el diseño de VoltShare frente a un modelo cloud, marcando qué está previsto y qué queda pendiente. El prototipo actual valida ideas con datos simulados en local; las características cloud y la mayoría de los actores dependerán de un despliegue futuro. Este análisis no debe interpretarse como una afirmación de que esas capacidades ya funcionan.
