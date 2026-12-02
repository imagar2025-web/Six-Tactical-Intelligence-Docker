# D06 — Funcionamiento técnico

## Traducción y reglas

La aplicación [Silver.scala](../../scripts/silver/Silver.scala) expresa mediante la API DataFrame el esquema JSON y las funciones `transformar` y `consolidar_partidas` de [silver.py](../../../R6-Tactical-Intelligence/src/silver.py). Bronze conserva el JSON original; `from_json` aplica un esquema explícito y `posexplode` mantiene el índice físico de cada elemento. Un resumen por hash comprueba identidad, equipos, resultado, jugadores, operadores, referencias y eventos; las aptitudes se calculan sin sustituir información desconocida por resultados deportivos.

El mismo paso de PySpark:

```python
base = bronze.select('sha256_rec', 'ruta_rec', F.from_json('json_original', esquema).alias('datos'))
base = base.select('sha256_rec', 'ruta_rec', 'datos.*')
equipos = base.select('sha256_rec', F.posexplode('teams').alias('indice_equipo', 'equipo')).select('sha256_rec', 'indice_equipo', 'equipo.*')
```

En Scala, tras expandir `datos.*`:

```scala
val base = bronze.select(col("sha256_rec"), col("ruta_rec"), from_json(col("json_original"), esquema).as("datos")).select(col("sha256_rec"), col("ruta_rec"), col("datos.*"))
val equipos = base.select(col("sha256_rec"), posexplode(col("teams")).as(Seq("indice_equipo", "equipo"))).select(col("sha256_rec"), col("indice_equipo"), col("equipo.*"))
```

Las colisiones de `(matchID, roundNumber, overtimeRoundNumber)` marcan todas las rondas físicas afectadas y generan INC-006. Las partidas agregan las rondas observadas, conservan conjuntos de valores contradictorios y mantienen nula la acreditación de cobertura completa. DQ-006 exige un ganador y un perdedor explícitos; R02 se conserva sin atribuir un resultado desconocido. Las aptitudes de composición y mapa-zona dependen de la aptitud de resultados.

| Entidad | Clave y granularidad |
|---|---|
| `metadatos_partida_replay` | `sha256_rec`, un replay físico |
| `partidas` | `matchID`, una partida lógica identificada |
| `rondas` | `sha256_rec`, una ronda física |
| `equipos_ronda` | `sha256_rec`, `indice_equipo` |
| `jugadores_ronda` | `sha256_rec`, `indice_jugador` |
| `eventos` | `sha256_rec`, `indice_evento` |
| `incidencias_calidad` | `sha256_rec`, `regla` |

## Ejecución reproducible

Desde `docker-edition`, detener temporalmente Bronze para reservar los workers. Confirmar previamente el número de la última versión de `replays_raw` mediante `DESCRIBE HISTORY delta.\`/opt/six/data/bronze/replays_raw\`` en Spark SQL. El ejemplo utiliza la versión 2 observada en la validación; seleccionar explícitamente la versión vigente en cada ejecución.

```powershell
docker compose -p six-d05-prueba1 --profile bronze stop bronze
docker exec six-d05-prueba1-master-1 sh /opt/six/scripts/silver/ejecutar.sh 2
# Después de la validación, recuperar Bronze con el checkpoint existente.
docker compose -p six-d05-prueba1 --profile bronze start bronze
```

El script compila los fuentes, crea un JAR temporal y ejecuta la clase `Silver`. La aplicación fija `versionAsOf`, rechaza Bronze vacío o con claves nulas o duplicadas y aplica MERGE en cada destino. Una interrupción entre destinos exige repetir la ejecución completa; no existe atomicidad entre las siete tablas. El borrado de incidencias obsoletas solo es seguro con una instantánea completa. La automatización de la ejecución, la coordinación entre procesos y la selección de la versión quedan fuera de D06.

Para reproducir la comparación, copiar el módulo original sin modificaciones al contenedor y ejecutar el validador con la misma versión:

```powershell
docker cp ..\R6-Tactical-Intelligence\src\silver.py six-d05-prueba1-master-1:/tmp/silver_referencia.py
docker exec six-d05-prueba1-master-1 /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master --py-files /tmp/silver_referencia.py /opt/six/scripts/silver/validar_equivalencia.py 2
```

Los contrastes y la procedencia de los resultados se documentan en [VALIDATION.md](VALIDATION.md). Los comandos actúan sobre el proyecto Docker nombrado; no modifican el proyecto Databricks.
