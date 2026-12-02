import java.nio.charset.StandardCharsets
import java.nio.file.{Files, Paths}
import org.apache.hadoop.fs.Path
import org.apache.spark.sql.SparkSession

/** Materializa las consultas del notebook Gold sobre versiones Silver explícitas. */
object Gold {
  val entradas = Seq("partidas", "rondas", "equipos_ronda", "jugadores_ronda", "incidencias_calidad", "metadatos_partida_replay", "eventos")
  val objetos = Seq("dim_partida", "dim_mapa", "dim_zona", "dim_operador", "dim_equipo", "dim_lado", "fact_ronda", "fact_ronda_equipo", "fact_jugador_ronda", "fact_composicion_ronda", "mart_composiciones", "mart_composiciones_mapa", "mart_composiciones_zona", "mart_equipos", "mart_operadores", "mart_cobertura_calidad")

  def main(args: Array[String]): Unit = {
    require(args.length == entradas.length, "Indicar siete versiones Silver en el orden documentado")
    val versiones = args.map(_.toLong)
    require(versiones.forall(_ >= 0), "Las versiones deben ser no negativas")
    val spark = SparkSession.builder.appName("six-gold-scala").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try {
      for ((nombre, version) <- entradas.zip(versiones)) {
        spark.read.format("delta").option("versionAsOf", version).load(s"/opt/six/data/silver/$nombre").createOrReplaceTempView(s"silver_$nombre")
        println(s"SILVER_FIJADA $nombre $version")
      }
      val consultas = objetos.map { nombre =>
        val ruta = Paths.get(s"/opt/six/scripts/gold/consultas/$nombre.sql")
        nombre -> new String(Files.readAllBytes(ruta), StandardCharsets.UTF_8)
      }.toMap
      val fs = org.apache.hadoop.fs.FileSystem.get(spark.sparkContext.hadoopConfiguration)
      // Analizar esquemas y destinos antes de modificar cualquier tabla Gold.
      for (nombre <- objetos) {
        val esperado = spark.sql(consultas(nombre))
        esperado.createOrReplaceTempView(s"gold_$nombre")
        val ruta = s"/opt/six/data/gold/$nombre"
        if (fs.exists(new Path(ruta))) {
          require(fs.exists(new Path(s"$ruta/_delta_log")), s"Destino existente no es Delta: $ruta")
          val actual = spark.read.format("delta").load(ruta).schema.fields.map(c => (c.name, c.dataType.simpleString)).toSeq
          val nuevo = esperado.schema.fields.map(c => (c.name, c.dataType.simpleString)).toSeq
          require(actual == nuevo, s"Esquema incompatible: $ruta")
        }
      }
      for (nombre <- objetos) {
        val ruta = s"/opt/six/data/gold/$nombre"
        val resultado = spark.sql(consultas(nombre))
        resultado.write.format("delta").mode("overwrite").save(ruta)
        // Las consultas posteriores leen la tabla completa ya materializada.
        spark.read.format("delta").load(ruta).createOrReplaceTempView(s"gold_$nombre")
        println(s"GOLD_TABLA_COMPLETADA $nombre")
      }
      println("GOLD_D07_COMPLETADA")
    } finally spark.stop()
  }
}
