# D05 — Bronze Structured Streaming

Estado: ejecución real parcial acreditada; D05 permanece abierta por las validaciones pendientes indicadas en VALIDATION.md. La autorización D05 sustituye la propuesta inicial. Solo existe modo continuo: fuente de archivos, trigger de cinco segundos, checkpoint `checkpoints/bronze` y reconciliación periódica del manifiesto cada 15 segundos en el mismo driver con exclusión mutua. No se implementan rate, availableNow ni modos alternativos.

Se conservan los esquemas de `01_bronze.ipynb`: `replays_raw` mantiene JSON, hashes, rutas, parser y fechas; `manifiesto_ingesta` mantiene ERROR y PROCESADO. Clave de ambas: sha256_rec. Reutilización por adaptación de reglas, esquemas, comparaciones null-safe y SQL MERGE; no se ejecuta ni modifica el notebook. Los widgets, Volumes y catálogo se sustituyen por parámetros y rutas Delta.

El sobre se conserva con readStream text de esquema explícito y se valida distribuido mediante mapPartitions, produciendo el esquema explícito del contrato v1. El parser estricto rechaza claves repetidas, tipos, versión y contenido incompatible; no usa inferencia ni UDF SQL. El hash se calcula sobre json_original codificado UTF-8 sin normalización. Los archivos y el checkpoint se preservan ante errores; la consulta falla sin confirmar ese microbatch.

Cada microbatch valida el manifiesto D04, fuentes y ambos destinos, inserta raw y después actualiza/inserta control. La fecha_ingesta existente se conserva. La reconciliación periódica registra ERROR sin eventos y aplaza PROCESADO hasta acreditar raw. La transición ERROR → PROCESADO exige misma ruta y parser. No existe atomicidad entre tablas: un fallo intermedio requiere repetir desde el checkpoint; el primer MERGE es idempotente. El bloqueo flock protege escritores cooperantes; el mutex del driver coordina consulta y reconciliación. Fallos de reconciliación se propagan y detienen la consulta.

Límites: la lectura del manifiesto completo es local al driver y adecuada al MVP; las comparaciones de destinos completos pueden ser costosas. No existe garantía exactly-once por el checkpoint. La reconciliación observa instantáneas y puede no ver estados transitorios más breves que su intervalo. Se deben validar permisos, semántica de filesystem, distribución y comportamiento real de Delta antes del cierre.

## D05.1 — Compatibilidad y procesamiento sin cambios

La versión preparada es Spark 4.1.0 con Delta 4.2.0 y Scala 2.13.17. Las etiquetas locales nuevas son `six-tactical-spark:4.1.0` y `six-tactical-jupyter:4.1.0`; las imágenes 4.1.4 no se eliminan. La imagen base es `apache/spark:4.1.0-scala2.13-java17-python3-ubuntu`. La construcción verificó Python 3.10.12 y Scala 2.13.17; las sesiones Spark leyeron el checkpoint sintético como se detalla en VALIDATION.md.

La firma de reconciliación combina SHA-256 de los bytes de una instantánea del manifiesto y último commit JSON local de raw. La primera reconciliación siempre se intenta. Tras éxito se conserva si quedan PROCESADO pendientes: no se considera reconciliación completa. Si la firma no cambia se omite Spark incluso con pendientes; la llegada de eventos o un nuevo commit raw obliga a reevaluar. Un fallo no confirma la firma; un reinicio la invalida. La optimización presupone volumen local y escritor único; no admite cambios externos de control que incumplan el bloqueo.

Se validan conflictos antes de construir inserciones y actualizaciones. ERROR → ERROR permite actualizar fecha y mensaje conservando ruta y parser; se mantiene la prohibición de regresión desde PROCESADO. Solo se ejecuta MERGE cuando existen cambios. Las previsiones se distinguen de métricas reales de operación Delta. No se desactivan checkpoints ni se cambia el orden raw → control.
