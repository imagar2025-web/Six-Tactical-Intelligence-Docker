# D05 — Decisiones

El esquema raw y control procede del notebook académico 01_bronze; se adapta su SQL a rutas. Se usa SQL MERGE para reutilizar las dependencias JVM Delta existentes, sin instalar el paquete Python delta-spark. `contrato.py` se distribuye con --py-files a los executors; el resto de módulos solo se utiliza en el driver. El driver se anuncia con DNS bronze y master spark://master:7077, client, sin reconstruir Spark.

El bucle principal revisa la terminación de la consulta y reconcilia cada 15 segundos con el mismo mutex que foreachBatch; cualquier error se propaga y ejecuta la parada. No se usa un segundo proceso escritor. El modo fuente texto conserva el sobre, y el esquema contrato se aplica tras la validación distribuida. Los sobres inválidos detienen el lote; no hay adopción ni descarte automático. Para resolver un evento inválido se requiere intervención y conservación de la evidencia; no se proporcionan operaciones automáticas de borrado o salto de checkpoints.

El hook FALLO_ENTRE_MERGE=1 está reservado a integración aislada: crea `bronze/.fallo_d05` y falla una vez después del MERGE raw. El siguiente arranque repite el lote y completa control. El marcador no debe utilizarse en operación normal. availableNow queda como mejora futura sin implementación.

## D05.1 — Fuentes y decisiones

Las [notas Delta 4.2.0](https://github.com/delta-io/delta/releases/tag/v4.2.0) indican Spark 4.1.0 como base del artefacto 4.1. La [incidencia 6867](https://github.com/delta-io/delta/issues/6867) describe el constructor ausente al reconstruir snapshots con un parche posterior. Esto fundamenta probar 4.1.0, pero no acredita todavía su funcionamiento local. El [Dockerfile oficial](https://github.com/apache/spark-docker/blob/master/4.1.0/scala2.13-java17-python3-ubuntu/Dockerfile) existe; el intento propio de inspeccionar el manifest en Docker Hub falló por restricciones de red. La [configuración Spark 4.1.0](https://github.com/apache/spark/blob/v4.1.0/pom.xml) declara Scala 2.13.17. No se alteró D04 ni el parser.

La omisión de reconciliaciones se decide sin jobs Spark, comparando una firma local. Los pendientes se conservan explícitamente, y una operación fallida nunca confirma su firma. El protocolo de recuperación entre MERGE se mantiene. Las métricas Delta se consultan solo tras escrituras reales. Spark utiliza WARN; los mensajes funcionales Python conservan INFO y lastProgress se registra solo al cambiar.

La construcción del 2 de diciembre de 2026 rechazó la etiqueta de imagen spark 4.1.0 preparada por inexistente. Se comprobó el manifiesto de apache/spark:4.1.0-scala2.13-java17-python3-ubuntu y se utilizó esa imagen oficial, sin cambiar las versiones requeridas. Se restituyó la comparación de contenido de claves raw existentes, eliminada en 727c50d, para conservar el rechazo de conflictos.
