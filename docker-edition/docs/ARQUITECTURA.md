# Arquitectura de Six Tactical Intelligence Docker Edition

## Propósito

Esta edición ejecuta localmente una canalización analítica para replays competitivos de Rainbow Six Siege. La arquitectura transforma eventos del juego en hechos, dimensiones y marts que pueden explorarse desde la aplicación y Power BI. La implementación de Docker traslada el procesamiento que se había desarrollado en Databricks a un clúster administrado por Compose; el proyecto Databricks permanece separado y no forma parte del despliegue local.

## Componentes y movimiento de datos

```mermaid
flowchart TD
  subgraph Ingesta
    R[REC original] --> S[Servicio de recepción]
    S --> P[Parser existente]
    P --> M[Manifiesto y evento JSON]
  end
  subgraph Spark local
    M --> B[Bronze · PySpark streaming]
    B --> C[Coordinador · snapshot confirmado]
    C --> V[Silver · Scala batch]
    V --> G[Gold · Scala + Spark SQL]
  end
  G -->|lectura por versión| X[Exportación de snapshot]
  X -->|una transacción| PG[(PostgreSQL)]
  PG --> API[FastAPI]
  API --> UI[Vue]
  PG --> BI[Power BI Desktop DirectQuery]
```

El volumen compartido aloja `landing`, las tablas Delta de las tres capas y los checkpoints. Los contenedores master y workers ejecutan Spark Standalone; los drivers batch corren secuencialmente desde el coordinador. PostgreSQL contiene los esquemas `gold`, `bi` y `operacion`. FastAPI accede a los esquemas de consulta mediante un usuario limitado y entrega al navegador la información que ya publicó el pipeline.

## Medallion e implementación híbrida

**Bronze** recibe eventos JSON validados con PySpark Structured Streaming. Un microbatch acredita entradas en Delta con claves y procedencia. El modo continuo permite incorporar archivos nuevos sin esperar un lote manual, mientras el checkpoint permite reanudar la lectura.

**Silver** trabaja en batch sobre un snapshot Bronze completo. Scala DataFrames normaliza partidas, rondas, equipos, jugadores, eventos y controles de calidad. Las tablas se actualizan con MERGE y mantienen claves y granularidades validadas. Las aptitudes `apto_resultados`, `apto_composiciones` y `apto_mapa_zona` delimitan qué observaciones respaldan cada análisis.

**Gold** ejecuta Scala y las consultas Spark SQL de la capa analítica. Produce seis dimensiones, cuatro hechos y seis marts. Los hechos guardan la granularidad de cada entidad observada; los marts reúnen métricas para análisis de composiciones, mapas, equipos, operadores y cobertura de calidad.

La combinación continua y batch responde a responsabilidades diferentes: Bronze acredita los eventos conforme llegan, y Silver/Gold recalculan un snapshot coherente por ejecución. Se evita mantener múltiples aplicaciones analíticas concurrentes en el clúster local.

## Delta Lake, snapshots y orquestación

Cada tabla Delta tiene su propio historial de commits. Por eso las versiones seleccionadas para una ejecución se guardan por tabla: siete entradas Silver y dieciséis objetos Gold pueden llevar números distintos. `versionAsOf` fija la lectura de Bronze o Gold, y el coordinador pasa a Gold el vector de versiones Silver registrado tras la finalización batch.

El coordinador sondea el historial Bronze y solo comienza cuando existe una versión superior a la última publicada. Ejecuta las aplicaciones Scala existentes de manera secuencial, registra sus etapas en PostgreSQL y exporta las versiones concretas de Gold. Un bloqueo de archivo y un advisory lock evitan dos coordinadores simultáneos. El último estado publicado se persiste en la base, de modo que un reinicio no depende de la memoria del proceso.

## Serving y consumidores

PostgreSQL funciona como serving layer relacional para herramientas que no leen Delta directamente. La publicación reemplaza los datos de las 16 tablas y actualiza las cinco vistas BI en una transacción. Los arrays y estructuras de Spark se almacenan en JSONB, conservando el contenido y orden para su consumo. Ante error, PostgreSQL revierte la transacción y mantiene el resultado anterior.

FastAPI ofrece recepción de REC y endpoints de lectura para las vistas publicadas, ejecuciones y estados de replay. La recepción delega en la rutina atómica existente y escribe sobre el volumen compartido; no controla Docker. Vue presenta Overview, Import Replays, Processing, Analytics y System Status. Su polling consulta la API cada 15 segundos.

Power BI Desktop consume PostgreSQL aparte mediante DirectQuery. Las cinco vistas (`bi.dashboard_01`–`05`) sostienen Overview, Coverage, Compositions, Operators y Teams. La aplicación web y el informe BI son clientes independientes de la misma publicación. DirectQuery vuelve a consultar el serving; no provoca un nuevo procesamiento analítico.

## Spark Standalone y recursos

Compose ejecuta un master y dos workers. Bronze limita su aplicación a un core; cada aplicación batch dispone de hasta tres cores y se ejecuta individualmente. Es una configuración inicial para compartir recursos entre streaming y análisis secuencial, no una garantía de capacidad para cargas mayores. El volumen `six-d05-prueba1_datos` y la caché Ivy permiten persistencia y reutilización local.

## Alcance demostrado y limitaciones

Las validaciones D05–D09 registran resultados, comandos y límites observados. La equivalencia de Silver y Gold corresponde a la muestra R01/R02; no constituye prueba de todos los posibles replays. D08 acredita la publicación transaccional y la recuperación ordenada probada. D09 valida rutas HTTP, carga, extracción y actualización de indicadores. La inspección visual de las cinco páginas web fue reportada por el usuario; las capturas quedan pendientes. D10 mantiene pendiente la demostración integral con Power BI. Docker Edition es un despliegue local y no proporciona por sí mismo alta disponibilidad, autenticación web, gobernanza empresarial o escalado administrado.

Documentación complementaria: [comparativa](COMPARATIVA.md), [operación](OPERACION.md), [fiabilidad](FIABILIDAD.md) y [evidencias](EVIDENCIAS_ROADMAP.md).
