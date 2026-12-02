import org.apache.spark.sql.SparkSession
import org.apache.spark.sql.functions._

/** Verificación de colisión lógica sin escribir en las tablas operativas. */
object ValidarColisiones {
  def main(args: Array[String]): Unit = {
    require(args.length == 1, "Debe indicarse la versión Bronze")
    val spark = SparkSession.builder.appName("colision-silver-sintetica").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try {
      val bronze = spark.read.format("delta").option("versionAsOf", args(0).toLong).load("/opt/six/data/bronze/replays_raw")
      val primera = bronze.where(col("sha256_rec") === "beef844ab81ea4b3e0de0301c99e7b0625a6c0fb4d65e929e6c9f9db47d3398e")
      val sintetico = primera.unionByName(primera.withColumn("sha256_rec", lit("sintetico")))
      val entidades = Silver.transformar(sintetico)
      val rondas = entidades("rondas")
      require(rondas.count() == 2)
      require(rondas.where(col("identidad_logica_conflictiva") && !col("apto_resultados") && !col("apto_composiciones") && !col("apto_mapa_zona")).count() == 2)
      require(entidades("incidencias_calidad").where(col("regla") === "INC-006").count() == 2)
      println("COLISION_D06_CORRECTA")
    } finally spark.stop()
  }
}
