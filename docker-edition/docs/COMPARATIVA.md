# Databricks y Docker Edition

Las dos ediciones comparten el objetivo Medallion y las reglas analíticas, pero despliegan y operan el cómputo de forma distinta. Databricks es la plataforma gestionada del proyecto original; Docker Edition traslada las capas validadas a infraestructura local controlada mediante Compose. No son dos nombres para el mismo runtime.

| Área | Proyecto Databricks | Docker Edition |
|---|---|---|
| Infraestructura | Plataforma y recursos Databricks gestionados | Master, workers y servicios definidos por Compose |
| Almacenamiento | Unity Catalog y almacenamiento asociado al workspace | Volumen Docker local con Delta Lake OSS y PostgreSQL |
| Cómputo | Runtime y capacidades Databricks disponibles en el workspace | Spark Standalone local, con dos workers en el MVP |
| Orquestación | Capacidades de la plataforma, según configuración del workspace | Servicio coordinador que sondea Bronze y encadena batch |
| Gobernanza | Unity Catalog y permisos del workspace | Archivos locales, roles PostgreSQL y puertos loopback |
| Lenguajes | PySpark y SQL en notebooks del proyecto | PySpark para Bronze; Scala DataFrames y Spark SQL para Silver/Gold |
| Consumo | Objetos publicados en Unity Catalog | PostgreSQL, FastAPI/Vue y Power BI DirectQuery independiente |
| Coste y operación | Depende de recursos y planes de plataforma; no se atribuyen cifras | No se han calculado costes monetarios; requiere administrar equipo, Docker, volúmenes y copias |

La edición Docker favorece reproducibilidad local y control de recursos sin activar servicios cloud. A cambio, el equipo local asume instalación, actualizaciones, disponibilidad, copias, credenciales y capacidad. Databricks reduce carga de administración de infraestructura e integra gobierno del workspace, a cambio de depender del servicio y de la configuración de recursos. La comparativa no atribuye ventajas universales ni estima ahorro económico.

## Adaptación de PySpark a Scala

La responsabilidad de Bronze se conserva en PySpark Structured Streaming. Silver mantiene el snapshot Bronze y adapta la normalización a DataFrames Scala. El fragmento real de [Silver.scala](../scripts/silver/Silver.scala) ilustra la selección fijada:

```scala
val bronze = spark.read.format("delta")
  .option("versionAsOf", version)
  .load("/opt/six/data/bronze/replays_raw")
```

La versión es un argumento de ejecución, no una inferencia a partir de otra tabla. La transformación se conserva como operaciones declarativas de DataFrame (`select`, `posexplode`, `groupBy`, agregaciones y joins), manteniendo las reglas de dominio y las claves de Silver. La validación D06 comparó las siete tablas con la implementación PySpark de referencia sobre R01/R02; véase [D06 VALIDATION](d06/VALIDATION.md).

## Reutilización de Spark SQL

Gold ejecuta en Scala las consultas SQL almacenadas en archivos `.sql`, en lugar de reescribir las métricas en una biblioteca nueva. [Gold.scala](../scripts/gold/Gold.scala) prepara las vistas Silver con versiones explícitas y carga las consultas existentes:

```scala
val esperado = spark.sql(consultas(nombre))
esperado.write.format("delta").mode("overwrite").save(ruta)
```

Las consultas de `scripts/gold/consultas/` constituyen la definición versionada de los 16 objetos. El notebook original se usó como referencia de validación D07; la validación comparó filas, claves y tipos en ambos sentidos para la muestra disponible. PostgreSQL sirve después los resultados mediante SQL de consumo; no redefine las métricas Gold.

## Interpretación

Una equivalencia observada entre implementaciones demuestra el comportamiento de esa muestra y versión; no acredita equivalencia para todo input posible ni paridad total de servicios entre plataformas. Cada entorno mantiene sus instrucciones y evidencias en sus respectivos directorios.
