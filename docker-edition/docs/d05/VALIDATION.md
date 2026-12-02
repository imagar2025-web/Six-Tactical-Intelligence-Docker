# D05 — Validación

Los apartados iniciales conservan resultados históricos; la ejecución posterior consta al final.

Pruebas sintéticas independientes, Windows Python 3.13.5:

```text
Ran 4 tests in 0.001s

OK
```

Se comprobaron contrato válido con Unicode, hash, versión booleana, rutas, nombre de archivo, campos ajenos y claves duplicadas. Compileall y `docker compose --profile bronze config --quiet` terminaron correctamente. Docker info devolvió acceso denegado al daemon. No se ejecutó PySpark ni MERGE ni reconciliación real; D05 no está validada. Los resultados locales no demuestran ejecución distribuida ni recuperación entre tablas. Procedimiento pendiente en TECNICA.md.

## D05.1 — Incidencia observada y preparación

La ejecución independiente comunicó R01 procesado y salida 1 al leer el checkpoint Delta Parquet de la versión 10 de control. Extractos facilitados:

```text
java.lang.NoSuchMethodError:
org.apache.spark.sql.execution.datasources.parquet.ParquetToSparkSchemaConverter.<init>(boolean, boolean, boolean, boolean, boolean, boolean, boolean)
org.apache.spark.sql.delta.Snapshot.getParquetFileSchemaAndRowCount
```

Job 890 y versión 10 para una sola ronda son observaciones comunicadas, no un benchmark. Los executors 0 y 1 con dirección 172.22.0.4 no acreditan dos workers físicos. El conflicto de 9082 puede impedir crear el contenedor del segundo worker; debe contrastarse con ps y registro del master, no se afirma como causa confirmada.

Pruebas locales D05.1, Python 3.13.5:

```text
Ran 6 tests in 0.001s

OK
```

Incluyen contrato y estado de caché de reconciliación (inicial, pendientes, cambios raw/manifiesto y fallo sin confirmar). Compileall y configuración Compose terminaron sin errores. Docker manifest inspect falló por red denegada; docker info devolvió acceso denegado al daemon. No se construyó la imagen nueva ni se ejecutaron las pruebas Spark. La incompatibilidad **no se declara resuelta**. `validar_checkpoint_delta.py`, `validar_optimizacion.py` y `comprobar_distribucion.py` están preparados y pendientes de ejecución.

## Ejecución real del 2 de diciembre de 2026

Docker Desktop 4.99.0 y Engine 29.9.3 respondieron. El puerto 9082 estaba ocupado por `six-tactical-docker-worker-2-1`; el proyecto recuperado utilizó 17178, 19180, 19181 y 19182. Se conservaron todos los volúmenes históricos. `docker compose build master` falló inicialmente por la etiqueta `spark:4.1.0-scala2.13-java17-python3-ubuntu` inexistente; con la imagen Apache se completó. La construcción comprobó Python 3.10.12 y Scala 2.13.17; Spark informó 4.1.0, Java 17.0.17 y se resolvió Delta 4.2.0.

En `six-d051-sintetico`, con volúmenes propios, `comprobar_distribucion.py` terminó correctamente: dos workers ALIVE, 2 cores y 2 GiB cada uno; tareas observadas en 172.23.0.3 y 172.23.0.4. `validar_checkpoint_delta.py` creó 15 registros, versiones 0–15 y checkpoint Parquet versión 10; la ejecución separada con `--leer` reconstruyó el snapshot y leyó los 15 registros. La primera ejecución de `validar_optimizacion.py` terminó correctamente con datos sintéticos, antes de restituir la comparación raw; la repetición sobre el código final se documenta a continuación.

En `six-d05-prueba1`, R01 existente tenía SHA-256 `beef844ab81ea4b3e0de0301c99e7b0625a6c0fb4d65e929e6c9f9db47d3398e`. Se publicó R02 de la misma grabación, SHA-256 `5f3d8ebc3221555cece77e381a35f32bcbe7f529b2738b293a5ccad481abd1a6`. La ingesta publicó su evento; el microbatch 1 insertó una fila en cada tabla, raw versión 2 y control versión 11, y terminó sin pendientes. Las consultas de lectura comprobaron 2 filas y 2 claves distintas en cada tabla, 2 estados PROCESADO, cero hashes JSON incorrectos, cero raw sin control y cero controles procesados sin raw. Los hashes JSON coincidieron entre tablas. Tras `docker compose -p six-d05-prueba1 --profile bronze restart bronze`, la reconciliación inicial indicó cero inserciones, cero actualizaciones y ningún pendiente; las mismas consultas repitieron los resultados 2/2. Esta observación demuestra el reinicio probado, no todos los escenarios de recuperación.

Comandos principales, desde `docker-edition` y con los puertos alternativos configurados:

```powershell
docker version
docker ps -a
docker volume ls
docker manifest inspect apache/spark:4.1.0-scala2.13-java17-python3-ubuntu
docker compose build master
docker compose -p six-d051-sintetico --profile bronze up -d --no-build master worker-1 worker-2
docker compose -p six-d051-sintetico exec -T master /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master /opt/six/scripts/comprobar_distribucion.py
docker compose -p six-d051-sintetico exec -T master /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master /opt/six/scripts/validar_checkpoint_delta.py
docker compose -p six-d051-sintetico exec -T master /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master /opt/six/scripts/validar_checkpoint_delta.py --leer
docker compose -p six-d051-final --profile bronze run --no-deps bronze /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=bronze /opt/six/streaming/validar_optimizacion.py
docker compose -p six-d05-prueba1 --profile bronze up -d --no-build master worker-1 worker-2 bronze
# Con COMPOSE_PROJECT_NAME=six-d05-prueba1: publicar_rec.ps1 -Ruta <R02 asociado a R01> -Nombre r02.rec
docker compose -p six-d05-prueba1 --profile bronze restart bronze
```

La verificación de tablas utilizó una sesión Spark local de solo lectura sobre el volumen existente, contando claves distintas, calculando SHA-256 de `json_original` y comparando claves mediante anti joins. La prueba de fallo sintético no se ejecutó sobre datos operativos. Permanecen pendientes los escenarios integrales D05 de la matriz de TECNICA.md, incluidos conflictos y hash incorrecto mediante streaming, incluidos escenarios de rechazo integral. No se declara cerrado D05 por estos resultados.

### Capturas recomendadas (pendientes)

| ID | Contenido y pantalla | Competencia | Archivo previsto |
|---|---|---|---|
| D05-01 | Master Spark en `http://localhost:19180`, dos workers ALIVE | Distribución y recursos | `../../assets/screenshots/d05-01-master.png` |
| D05-02 | Spark UI de aplicación con tareas en ambos workers; ejecutar de nuevo la prueba de distribución si es necesario | Ejecución distribuida | `../../assets/screenshots/d05-02-tareas.png` |
| D05-03 | Salida de lectura de checkpoint versión 10 desde la segunda sesión | Delta y recuperación | `../../assets/screenshots/d05-03-checkpoint.png` |
| D05-04 | Consulta de ambas tablas con recuento 2/2 y estados, antes y después del reinicio | Calidad e idempotencia Bronze | `../../assets/screenshots/d05-04-bronze.png` |
| D05-05 | Logs del microbatch R02 y reconciliación tras reinicio | Monitorización y trazabilidad | `../../assets/screenshots/d05-05-reinicio.png` |

No se han creado capturas; las rutas son destinos previstos bajo `docker-edition/docs/assets/screenshots/`.

La repetición de `validar_optimizacion.py` en `six-d051-final` con el código final terminó con salida 0 y `OPTIMIZACION_D051_CORRECTA`. Cubrió no-op, ERROR actualizado, pendiente raw, fallo sintético entre MERGE, recuperación y repetición. La comparación se verificó además directamente sobre la tabla sintética conservada: una misma clave con ruta distinta produjo `CONFLICTO_RAW_RECHAZADO`, salida 0. La prueba se conserva como `streaming/validar_conflicto_raw.py`; no acredita por sí sola el rechazo extremo a extremo desde streaming.
