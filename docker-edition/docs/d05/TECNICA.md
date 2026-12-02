# D05 — Ejecución e integración pendiente

Desde PowerShell, en docker-edition, utilizar un nombre de proyecto nuevo. No reutilizar ni eliminar volúmenes históricos. Los comandos no se han ejecutado en esta revisión.

```powershell
$env:COMPOSE_PROJECT_NAME = 'six-d05-prueba1'
$volumenes = @(docker volume ls --format '{{.Name}}')
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron consultar volúmenes' }
if ($volumenes -contains 'six-d05-prueba1_datos') { throw 'El volumen ya existe; elegir otro proyecto' }
docker compose up -d --no-build master worker-1 worker-2 ingestion
docker compose --profile bronze up -d --no-build bronze
.\publicar_rec.ps1 -Ruta '<ruta_R01>' -Nombre 'r01.rec'
# Confirmar el primer microbatch en logs antes de la segunda llegada.
docker compose logs bronze
.\publicar_rec.ps1 -Ruta '<ruta_R02>' -Nombre 'r02.rec'
docker compose logs bronze
```

Las imágenes Spark e ingesta ya deben existir. No se necesita construir ninguna imagen para el código Bronze montado. Para comprobar resultados:

```powershell
docker compose --profile bronze exec -T bronze /opt/spark/bin/spark-sql --master spark://master:7077 --conf spark.driver.host=bronze -e 'SELECT count(*), count(DISTINCT sha256_rec) FROM delta.`/opt/six/data/bronze/replays_raw`'
docker compose --profile bronze stop bronze
docker compose --profile bronze up -d --no-build bronze
```

Esperar dos raw únicos, hashes correctos y control coherente. Los eventos son rondas reales únicamente cuando proceden de R01/R02. Comprobar la interfaz del master y Spark UI para tareas en executors de workers; el master configurado por sí solo no acredita distribución. Los ficheros D04 tienen permisos restringidos; inspeccionar UID/GID si falla la lectura. No usar root ni permisos 777.

Matriz pendiente:

- Publicar dos REC reales después de arrancar y repetir una copia: raw permanece único.
- Introducir un REC de prueba inválido, identificado como sintético, con el helper D04: tras su ERROR y sin eventos nuevos, control debe registrarlo por reconciliación.
- Para ERROR → PROCESADO, usar fixtures sintéticas del mismo hash/ruta/parser en un proyecto nuevo, validar primero ERROR y después el evento acreditado y manifiesto PROCESADO. No alterar manifiestos productivos ni presentar ese caso como replay real. Esta prueba todavía requiere preparar la fixture.
- Crear eventos incompatibles únicamente en un proyecto de prueba y conservarlos: hash incorrecto, claves repetidas, dos sobres de igual hash y distinto contenido. La consulta debe fallar y el checkpoint no debe confirmarlos.
- Reiniciar bronze con el mismo volumen/checkpoint y verificar ausencia de duplicados. Reiniciar contenedores del proyecto sin borrar el volumen y repetir lecturas de ambas tablas e historias.
- Para fallo entre MERGE, en otro proyecto nuevo establecer `$env:FALLO_ENTRE_MERGE = '1'` antes del arranque; esperar el fallo sintético y reiniciar con `0`. Confirmar recuperación, contenido y fecha_ingesta estable. El marcador de prueba queda conservado en ese volumen.
- El reprocesamiento controlado exige un proyecto nuevo y destinos aislados; no borrar el checkpoint operativo. La prueba de replay contra destinos existentes con checkpoint nuevo necesita preparar el montaje aislado y exclusión de escritores, y no está automatizada.

Conservar logs por lote, métricas Delta, checkpoint y volúmenes. La prueba integral y las fixtures de transiciones/conflictos no están automatizadas todavía; D05 debe permanecer abierta hasta completar y revisar estas evidencias.

## Fixtures sintéticas reproducibles

Para transición, duplicación y rechazo, utilizar otro proyecto nuevo y sin ingestion activo. La herramienta se niega a operar sobre un manifiesto con otras claves y marca el volumen como exclusivo de pruebas. No utiliza datos reales ni ejecuta el parser Go:

```powershell
$env:COMPOSE_PROJECT_NAME = 'six-d05-sintetico1'
docker compose --profile bronze up -d --no-build bronze
docker compose --profile bronze exec -T bronze python /opt/six/streaming/fixtures.py preparar
# Esperar al menos un ciclo de reconciliación y consultar control: ERROR.
docker compose --profile bronze exec -T bronze /opt/spark/bin/spark-sql --master spark://master:7077 --conf spark.driver.host=bronze -e 'SELECT sha256_rec, estado_extraccion FROM delta.`/opt/six/data/bronze/manifiesto_ingesta`'
docker compose --profile bronze exec -T bronze python /opt/six/streaming/fixtures.py publicar
# Comprobar PROCESADO, una fila raw y su hash antes de continuar.
docker compose --profile bronze exec -T bronze python /opt/six/streaming/fixtures.py duplicar
# Comprobar que raw sigue con una fila única.
docker compose --profile bronze exec -T bronze python /opt/six/streaming/fixtures.py conflicto
docker compose logs bronze
```

La acción conflicto publica otro sobre de la misma clave con contenido distinto: la consulta debe fallar y no sobrescribir raw. Para hash incorrecto repetir en otro proyecto nuevo con preparar, publicar y hash_incorrecto, sin reutilizar el volumen del conflicto. Son procedimientos pendientes de ejecución, no resultados. Para fallo entre MERGE se puede repetir la misma fixture en otro proyecto con FALLO_ENTRE_MERGE=1; después reiniciar con 0 y comprobar convergencia. Todos los volúmenes quedan conservados.
