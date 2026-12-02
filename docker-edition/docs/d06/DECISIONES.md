# D06 — Decisiones

Se utiliza un diseño híbrido: el servicio Bronze permanece en PySpark y Silver se ejecuta en Scala sobre el mismo Spark Standalone. La separación permite trasladar las reglas de normalización sin rehacer la ingesta ni introducir streaming con estado. La captura de nuevas llegadas corresponde a D08; Silver se invoca como batch explícito.

Se emplea `scala.tools.nsc.Main` y el JDK incluidos en la imagen Spark, con su propio conjunto de JAR; no se instala sbt ni una dependencia adicional. El script compila en un directorio temporal nuevo y crea un JAR para `spark-submit`. La etiqueta de imagen no está fijada por digest, por lo que la reproducción requiere conservar o identificar la imagen utilizada.

El número de versión Bronze es obligatorio y se aplica con `versionAsOf` antes de construir todas las entidades. Es responsabilidad del operador seleccionar la última versión confirmada para una actualización corriente; no se infiere automáticamente. Las siete operaciones MERGE son transacciones independientes: un fallo intermedio puede dejar destinos en versiones de ejecución distintas y requiere repetir la misma instantánea completa. No se eliminan filas obsoletas de entidades ordinarias; se conserva el borrado de incidencias ausentes en la fuente completa, conforme al notebook original.

Unity Catalog, widgets y tablas administradas del notebook se sustituyen por rutas Delta locales y un argumento de versión. Las rutas se comparten por el volumen Docker; no aportan los controles de gobierno de Unity Catalog ni transacciones entre tablas. La comparación de esquemas previa a escritura en `partidas` y `metadatos_partida_replay` conserva la comprobación del notebook.
