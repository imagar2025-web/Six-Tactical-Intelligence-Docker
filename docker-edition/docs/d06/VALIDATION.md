# D06 — Validación

## Ejecución observada

El 2 de diciembre de 2026 se ejecutó Scala en `six-d05-prueba1`, con Spark 4.1.0, Scala 2.13.17 y Delta 4.2.0. El volumen `six-d05-prueba1_datos` contenía `replays_raw` hasta la versión 2 y el directorio Silver estaba vacío. Se detuvo Bronze durante las aplicaciones para evitar competencia por los recursos y se conservó su checkpoint. El compilador incluido en la imagen terminó con advertencias de deprecación; las ejecuciones Scala finalizaron con código 0 y notificaron las siete tablas.

La comparación ejecutó el módulo PySpark original copiado sin cambios al contenedor y las funciones Scala sobre la misma versión 2. Se compararon nombres y tipos SQL, recuentos, claves y diferencias en ambos sentidos mediante `exceptAll`. La primera ejecución Scala y la referencia PySpark produjeron:

| Tabla | Filas | Claves distintas | Diferencias |
|---|---:|---:|---:|
| `metadatos_partida_replay` | 2 | 2 | 0 |
| `partidas` | 1 | 1 | 0 |
| `rondas` | 2 | 2 | 0 |
| `equipos_ronda` | 4 | 4 | 0 |
| `jugadores_ronda` | 20 | 20 | 0 |
| `eventos` | 14 | 14 | 0 |
| `incidencias_calidad` | 4 | 4 | 0 |

No se observaron claves nulas. Las comprobaciones de correspondencia entre Bronze, metadatos y rondas, de referencias de las entidades a rondas y de dependencia entre aptitudes terminaron correctamente. R02 (`5f3d8ebc3221555cece77e381a35f32bcbe7f529b2738b293a5ccad481abd1a6`) presentó una incidencia DQ-006 y las tres aptitudes en falso. R01 (`beef844ab81ea4b3e0de0301c99e7b0625a6c0fb4d65e929e6c9f9db47d3398e`) presentó las tres aptitudes en verdadero. El conjunto de incidencias incluyó una de cada regla DQ-006, DQ-008, DQ-009 y DQ-010; no se infiere su causa sin evidencia adicional.

Dos reejecuciones con la misma instantánea terminaron. La comparación de cada tabla actual contra su versión Delta 1 anterior a las reejecuciones devolvió cero diferencias en ambos sentidos, iguales recuentos y ausencia de claves nulas y duplicadas. El validador concluyó con `IDEMPOTENCIA_D06_CORRECTA`. El MERGE puede crear nuevas versiones Delta aun sin cambios de contenido; la idempotencia acreditada se refiere al contenido y las claves.

```powershell
# Desde docker-edition, con Bronze detenido temporalmente:
docker exec six-d05-prueba1-master-1 sh /opt/six/scripts/silver/ejecutar.sh 2
docker cp ..\R6-Tactical-Intelligence\src\silver.py six-d05-prueba1-master-1:/tmp/silver_referencia.py
docker exec six-d05-prueba1-master-1 /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master --py-files /tmp/silver_referencia.py /opt/six/scripts/silver/validar_equivalencia.py 2
docker exec six-d05-prueba1-master-1 /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master /opt/six/scripts/silver/validar_reejecucion.py 1
```

El último argumento del segundo validador es la versión anterior de cada tabla Silver, no la versión Bronze. La equivalencia de R01/R02 no demuestra todos los casos posibles; el borrado de incidencias obsoletas sigue la cláusula original, pero no se provocó una incidencia obsoleta en datos operativos. Tampoco se validaron fallos intermedios entre tablas ni concurrencia de dos ejecuciones Silver.

## Capturas pendientes

| ID | Pantalla o comando | Competencia | Destino previsto |
|---|---|---|---|
| D06-01 | Master Spark `http://localhost:19180`, workers registrados y aplicación Silver activa durante una nueva ejecución | Spark distribuido | `../../assets/screenshots/d06-01-master.png` |
| D06-02 | Salida de `validar_equivalencia.py 2` con los siete recuentos y diferencias | Calidad y equivalencia | `../../assets/screenshots/d06-02-equivalencia.png` |
| D06-03 | Consulta Spark SQL de `rondas` e `incidencias_calidad` para R02 y DQ-006 | Calidad y aptitud analítica | `../../assets/screenshots/d06-03-r02.png` |
| D06-04 | Salida de `validar_reejecucion.py 1` | Idempotencia y Delta | `../../assets/screenshots/d06-04-reejecucion.png` |

Las capturas son propuestas y no se han generado. Los destinos corresponden a `docker-edition/docs/assets/screenshots/`.

La prueba `ValidarColisiones` construyó en memoria dos hashes físicos con la misma identidad lógica a partir de R01; las dos rondas quedaron con las tres aptitudes en falso y ambas generaron INC-006. Finalizó con `COLISION_D06_CORRECTA`, sin escribir tablas. La salida representa únicamente ese escenario sintético.

La cobertura DP-750 se relaciona con transformación distribuida mediante Spark, tablas Delta, calidad e idempotencia. La correspondencia exacta con el enunciado y las competencias evaluadas sigue pendiente de contraste documental; las capturas propuestas no son evidencia creada.

Tras finalizar las aplicaciones Silver se inició nuevamente Bronze. La reconciliación inicial registró cero inserciones y actualizaciones, `pendientes=False`, y el master notificó dos workers `ALIVE`. No se retiraron volúmenes ni checkpoints.

Para repetir la prueba sintética de colisión después de compilar con `ejecutar.sh`, localizar el JAR temporal más reciente y ejecutar `spark-submit --class ValidarColisiones` con el argumento `2`; el fuente de la prueba es [ValidarColisiones.scala](../../scripts/silver/ValidarColisiones.scala).
