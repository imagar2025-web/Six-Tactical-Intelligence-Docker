# D07 — Funcionamiento técnico

## Modelo dimensional

Cada objeto procede de una consulta del notebook original; las claves indicadas describen su granularidad. Las claves de agrupación de `mart_cobertura_calidad` pueden contener valores desconocidos, que se conservan.

| Objeto | Granularidad o clave |
|---|---|
| `dim_partida` | `matchID` |
| `dim_mapa` | `mapa_id` |
| `dim_zona` | `mapa_id`, `site` |
| `dim_operador` | `operador_id` |
| `dim_equipo` | `equipo` |
| `dim_lado` | `lado` |
| `fact_ronda` | `sha256_rec` |
| `fact_ronda_equipo` | `sha256_rec`, `indice_equipo` |
| `fact_jugador_ronda` | `sha256_rec`, `indice_jugador` |
| `fact_composicion_ronda` | `sha256_rec`, `indice_equipo` |
| `mart_composiciones` | `lado`, `operadores` |
| `mart_composiciones_mapa` | `lado`, `mapa_id`, `operadores` |
| `mart_composiciones_zona` | `lado`, `mapa_id`, `site`, `operadores` |
| `mart_equipos` | `equipo`, `lado` |
| `mart_operadores` | `operador_id`, `lado` |
| `mart_cobertura_calidad` | `matchID`, `mapa_id` |

`fact_ronda_equipo` conserva el resultado original y solo informa `resultado_valido` si la ronda es apta. Las composiciones exigen una ronda apta, resultado conocido y cinco operadores identificados y distintos; sus identificadores se ordenan. Las agregaciones de win rate excluyen resultados desconocidos del denominador y mantienen `NULL` cuando no existen observaciones válidas. El pick rate utiliza oportunidades de composiciones válidas por lado y selecciones válidas; la falta de oportunidades produce `NULL`. La cobertura agrega rondas, aptitudes e incidencias sin deducir causas.

El SQL original para hechos de equipo se mantiene en [fact_ronda_equipo.sql](../../scripts/gold/consultas/fact_ronda_equipo.sql); la ejecución Scala fija las entradas y registra vistas temporales:

```scala
spark.read.format("delta").option("versionAsOf", version).load(s"/opt/six/data/silver/$nombre").createOrReplaceTempView(s"silver_$nombre")
```

La consulta se ejecuta sin modificar su lógica y el resultado se materializa:

```scala
val resultado = spark.sql(consultas(nombre))
resultado.write.format("delta").mode("overwrite").save(ruta)
```

## Procedimiento

Desde `docker-edition`, comprobar que no haya escritores Silver o Gold activos y elegir las siete versiones de una ejecución Silver completa. Los argumentos corresponden, por orden, a `partidas`, `rondas`, `equipos_ronda`, `jugadores_ronda`, `incidencias_calidad`, `metadatos_partida_replay` y `eventos`. La versión 3 de cada tabla fue la utilizada en la validación; no presupone que versiones numéricamente iguales representen siempre una ejecución completa.

```powershell
docker compose -p six-d05-prueba1 --profile bronze stop bronze
docker exec six-d05-prueba1-master-1 sh /opt/six/scripts/gold/ejecutar.sh 3 3 3 3 3 3 3
docker compose -p six-d05-prueba1 --profile bronze start bronze
```

La aplicación registra todas las entradas con `versionAsOf`, analiza las 16 consultas y verifica los destinos antes de materializar. Tras cada escritura, la tabla materializada se registra como vista para las consultas siguientes. No existe atomicidad conjunta ni protección automática frente a otros escritores. Ante fallo, conservar los datos, verificar las versiones de entrada y repetir la ejecución completa; no eliminar checkpoints ni volúmenes.

La comparación con el notebook original y la comprobación de reejecución se reproducen con los comandos de [VALIDATION.md](VALIDATION.md). Las consultas de dashboard continúan en el notebook de referencia; se adaptarán a las rutas de Docker en D09.
