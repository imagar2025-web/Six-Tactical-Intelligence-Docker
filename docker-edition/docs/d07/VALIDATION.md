# D07 — Validación

## Ejecución y procedencia

El 2 de diciembre de 2026 se ejecutó Gold en Scala sobre el clúster `six-d05-prueba1`, Spark 4.1.0, Scala 2.13.17 y Delta 4.2.0. Las siete entradas Silver utilizaron explícitamente la versión 3, correspondiente a la última ejecución D06 completada sobre Bronze versión 2. Antes de empezar, el master solo registraba Bronze como aplicación activa; no se ejecutaron escrituras Silver o Gold concurrentes durante las pruebas. Bronze se detuvo temporalmente para reservar recursos y se recuperó al finalizar. Gold estaba vacío antes de la primera escritura.

La aplicación compiló con el compilador incluido en Spark y finalizó con `GOLD_D07_COMPLETADA`. Se copió el notebook original al contenedor para el contraste; el notebook de origen no se modificó. El validador reconstruyó las consultas directamente desde su celda original con vistas de referencia sobre las mismas versiones, comparó nombres y tipos SQL, las claves agrupadas y todas las filas en ambos sentidos mediante `exceptAll`. El resultado fue cero diferencias en los 16 objetos y ausencia de claves duplicadas; las dimensiones y hechos tampoco presentaron claves nulas.

| Objeto | Filas | Claves distintas | Diferencias con la referencia |
|---|---:|---:|---:|
| `dim_partida` | 1 | 1 | 0 |
| `dim_mapa` | 1 | 1 | 0 |
| `dim_zona` | 1 | 1 | 0 |
| `dim_operador` | 17 | 17 | 0 |
| `dim_equipo` | 2 | 2 | 0 |
| `dim_lado` | 2 | 2 | 0 |
| `fact_ronda` | 2 | 2 | 0 |
| `fact_ronda_equipo` | 4 | 4 | 0 |
| `fact_jugador_ronda` | 20 | 20 | 0 |
| `fact_composicion_ronda` | 2 | 2 | 0 |
| `mart_composiciones` | 2 | 2 | 0 |
| `mart_composiciones_mapa` | 2 | 2 | 0 |
| `mart_composiciones_zona` | 2 | 2 | 0 |
| `mart_equipos` | 2 | 2 | 0 |
| `mart_operadores` | 17 | 17 | 0 |
| `mart_cobertura_calidad` | 1 | 1 | 0 |

La comprobación agrupada observó dos resultados desconocidos para los dos equipos de R02, cero resultados informados para rondas no aptas, dos composiciones válidas y ninguna composición con tamaño, unicidad, orden o resultado incorrectos. La cobertura total fue de 2 rondas, 1 apta para resultados, 1 para composiciones, 1 para mapa-zona y 4 incidencias. Los cinco marts de win rate no mostraron errores de conteos ni denominador. En las composiciones, Attack obtuvo 1 victoria en 1 observación y Defense 0 en 1; los win rates fueron respectivamente 1 y 0. En los operadores se observaron una oportunidad por lado y ejemplos de pick rate 1 para una selección válida y 0 para operadores sin selección válida; se verificaron los rangos y la fórmula frente a las oportunidades disponibles. El validador terminó con `VALIDACION_GOLD_D07_CORRECTA`.

Una segunda ejecución con las mismas entradas terminó correctamente. Se comparó cada tabla actual con su versión Delta 0 inicial, con `exceptAll` en ambos sentidos: las 16 conservaron el mismo multiconjunto de filas, por lo que conservaron también la unicidad acreditada en la primera ejecución. El proceso terminó con `IDEMPOTENCIA_GOLD_D07_CORRECTA`. La escritura completa puede crear versiones Delta adicionales aunque los resultados sean iguales.

Tras las pruebas, Bronze se inició con el checkpoint existente; su reconciliación inicial registró cero inserciones, cero actualizaciones y `pendientes=False`. Los dos workers figuraron `ALIVE`. No se crearon contenedores temporales en D07: se usó `docker exec` en el master existente y no fue necesario retirar ninguno. No se intervino en otros proyectos ni se eliminaron volúmenes, imágenes o cachés.

## Comandos ejecutados

Desde `docker-edition`, con las versiones coordinadas y Bronze detenido:

```powershell
docker exec six-d05-prueba1-master-1 sh /opt/six/scripts/gold/ejecutar.sh 3 3 3 3 3 3 3
docker cp ..\R6-Tactical-Intelligence\notebooks\03_gold.ipynb six-d05-prueba1-master-1:/tmp/gold_original_d07.ipynb
docker exec six-d05-prueba1-master-1 /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master /opt/six/scripts/gold/validar_gold.py /tmp/gold_original_d07.ipynb 3 3 3 3 3 3 3
# Repetir ejecutar.sh con las mismas versiones y comparar con la versión Gold 0:
docker exec six-d05-prueba1-master-1 /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=master /opt/six/scripts/gold/validar_reejecucion.py 0
```

El último argumento del validador de reejecución es la versión Gold inicial de cada destino, no una versión Silver. El registro del master correspondiente a D07 se conservó localmente en `docs/d07/evidencias/master-d07.log`; por la regla `*.log` del proyecto no se incorpora automáticamente a Git. Las salidas relevantes y recuentos se recogen en este documento; ese registro del master no sustituye la salida completa de los drivers.

La equivalencia observada corresponde a R01/R02 y no demuestra todos los valores posibles. El control de versiones entre tablas y la exclusión de escritores son manuales; no existe atomicidad conjunta de Gold ni se simularon fallos intermedios. El cálculo de cobertura se contrastó con la referencia sobre esta muestra. D08 y D09 permanecen pendientes. La correspondencia exacta con las competencias DP-750 requiere contrastar el enunciado; esta fase aporta ejecución Spark SQL, modelado dimensional, Delta y verificaciones de calidad.
