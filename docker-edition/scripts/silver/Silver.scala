import org.apache.spark.sql.{Column, DataFrame, SparkSession}
import org.apache.spark.sql.functions._
import org.apache.spark.sql.types._

/** Normalización Silver por instantánea completa de Bronze. */
object Silver {
  def campo(nombre: String, tipo: DataType): StructField = StructField(nombre, tipo, true)
  val identidad = StructType(Seq(campo("name", StringType), campo("id", StringType)))
  val equipo = StructType(Seq(campo("name", StringType), campo("role", StringType), campo("won", BooleanType), campo("score", IntegerType), campo("startingScore", IntegerType), campo("winCondition", StringType)))
  val jugador = StructType(Seq(campo("id", StringType), campo("profileID", StringType), campo("username", StringType), campo("teamIndex", IntegerType), campo("operator", identidad), campo("spawn", StringType), campo("startingRoom", StringType)))
  val evento = StructType(Seq(campo("type", identidad), campo("username", StringType), campo("target", StringType), campo("time", StringType), campo("timeInSeconds", IntegerType), campo("elapsedSeconds", IntegerType), campo("phase", StringType), campo("operator", identidad), campo("weaponID", StringType), campo("headshot", BooleanType), campo("teamKill", BooleanType)))
  val esquema = StructType(Seq(campo("matchID", StringType), campo("roundNumber", IntegerType), campo("overtimeRoundNumber", IntegerType), campo("timestamp", StringType), campo("gameVersion", StringType), campo("codeVersion", StringType), campo("map", identidad), campo("site", StringType), campo("teams", ArrayType(equipo)), campo("players", ArrayType(jugador)), campo("matchFeedback", ArrayType(evento))))

  def transformar(bronze: DataFrame): Map[String, DataFrame] = {
    val base = bronze.select(col("sha256_rec"), col("ruta_rec"), from_json(col("json_original"), esquema).as("datos")).select(col("sha256_rec"), col("ruta_rec"), col("datos.*"))
    val metadatos = base.select(col("sha256_rec"), col("matchID"), col("gameVersion"), col("codeVersion"), col("timestamp"), col("map.id").as("mapa_id"), col("map.name").as("mapa"))
    val rondas_base = base.select(col("sha256_rec"), col("matchID"), col("roundNumber"), col("overtimeRoundNumber"), col("timestamp"), col("gameVersion"), col("codeVersion"), col("map.id").as("mapa_id"), col("map.name").as("mapa"), col("site"), size(col("matchFeedback")).as("cantidad_eventos"))
    // La posición conserva la granularidad física de cada replay.
    val equipos = base.select(col("sha256_rec"), posexplode(col("teams")).as(Seq("indice_equipo", "equipo"))).select(col("sha256_rec"), col("indice_equipo"), col("equipo.*"))
    val jugadores = base.select(col("sha256_rec"), posexplode(col("players")).as(Seq("indice_jugador", "jugador"))).select(col("sha256_rec"), col("indice_jugador"), col("jugador.id").as("source_player_id"), col("jugador.profileID").as("profileID"), col("jugador.username").as("username"), col("jugador.teamIndex").as("teamIndex"), col("jugador.operator.id").as("operador_id"), col("jugador.operator.name").as("operador"), col("jugador.spawn").as("spawn"), col("jugador.startingRoom").as("startingRoom"))
    val eventos = base.select(col("sha256_rec"), posexplode(col("matchFeedback")).as(Seq("indice_evento", "evento"))).select(col("sha256_rec"), col("indice_evento"), col("evento.type.id").as("tipo_id"), col("evento.type.name").as("tipo"), col("evento.username").as("username"), col("evento.target").as("target"), col("evento.time").as("time"), col("evento.timeInSeconds").as("timeInSeconds"), col("evento.elapsedSeconds").as("elapsedSeconds"), col("evento.phase").as("phase"), col("evento.operator.id").as("operador_id"), col("evento.weaponID").as("weapon_id"), col("evento.headshot").as("headshot"), col("evento.teamKill").as("teamKill"))
    val claves = Seq("matchID", "roundNumber", "overtimeRoundNumber")
    val validas = rondas_base.where(col("matchID").isNotNull && length(trim(col("matchID"))) > 0 && col("roundNumber").isNotNull && col("overtimeRoundNumber").isNotNull)
    val colisiones = validas.groupBy(claves.map(col): _*).count().where(col("count") > 1).select(claves.map(col): _*)
    val conflictivos = validas.join(colisiones, claves, "inner").select("sha256_rec").withColumn("identidad_logica_conflictiva", lit(true))
    val resumen_equipos = equipos.groupBy("sha256_rec").agg(count(lit(1)).as("numero_equipos"), sum(when(col("won") === true, 1).otherwise(0)).as("ganadores"), sum(when(col("won") === false, 1).otherwise(0)).as("perdedores"), sum(when(col("role") === "Attack", 1).otherwise(0)).as("ataques"), sum(when(col("role") === "Defense", 1).otherwise(0)).as("defensas"), sum(when(col("score").isNull || col("startingScore").isNull || col("won").isNull || ((col("won") === true) && (col("score") =!= col("startingScore") + 1)) || ((col("won") === false) && (col("score") =!= col("startingScore"))), 1).otherwise(0)).as("marcadores_invalidos"))
    val operador_valido = when(col("operador_id").isNotNull && !trim(col("operador_id")).isin("", "0") && col("operador").isNotNull && length(trim(col("operador"))) > 0, col("operador_id"))
    val nombre_valido = when(col("username").isNotNull && length(trim(col("username"))) > 0, col("username"))
    val por_equipo = jugadores.groupBy("sha256_rec", "teamIndex").agg(count(lit(1)).as("jugadores"), count(operador_valido).as("operadores"), countDistinct(operador_valido).as("operadores_distintos"), count(nombre_valido).as("nombres"), countDistinct(nombre_valido).as("nombres_distintos"))
    val con_jugadores = equipos.select(col("sha256_rec"), col("indice_equipo").as("teamIndex")).join(por_equipo, Seq("sha256_rec", "teamIndex"), "left")
    val resumen_jugadores = con_jugadores.groupBy("sha256_rec").agg(sum(when(coalesce(col("jugadores"), lit(0)) =!= 5, 1).otherwise(0)).as("equipos_sin_cinco"), sum(when((coalesce(col("operadores"), lit(0)) =!= 5) || (coalesce(col("operadores_distintos"), lit(0)) =!= 5), 1).otherwise(0)).as("equipos_operadores_invalidos"), sum(when((coalesce(col("nombres"), lit(0)) =!= 5) || (coalesce(col("nombres_distintos"), lit(0)) =!= 5), 1).otherwise(0)).as("participaciones_invalidas"))
    val referencias = jugadores.join(equipos.select(col("sha256_rec"), col("indice_equipo").as("teamIndex")), Seq("sha256_rec", "teamIndex"), "left_anti").groupBy("sha256_rec").count().withColumnRenamed("count", "referencias_invalidas")
    val ids = jugadores.where(col("source_player_id").isNotNull).groupBy("sha256_rec", "source_player_id").count().where(col("count") > 1).select("sha256_rec").distinct().withColumn("ids_repetidos", lit(true))
    val invalidos = eventos.where(col("tipo_id").isNull || col("tipo").isNull || col("timeInSeconds") < 0 || col("elapsedSeconds") < 0).select("sha256_rec").distinct().withColumn("eventos_invalidos", lit(true))
    val controles_base = rondas_base.join(resumen_equipos, Seq("sha256_rec"), "left").join(resumen_jugadores, Seq("sha256_rec"), "left").join(referencias, Seq("sha256_rec"), "left").join(ids, Seq("sha256_rec"), "left").join(invalidos, Seq("sha256_rec"), "left").join(conflictivos, Seq("sha256_rec"), "left")
    val controles_llenos = controles_base.na.fill(Map[String, Any]("numero_equipos" -> 0, "ganadores" -> 0, "perdedores" -> 0, "ataques" -> 0, "defensas" -> 0, "marcadores_invalidos" -> 0, "equipos_sin_cinco" -> 0, "equipos_operadores_invalidos" -> 0, "participaciones_invalidas" -> 0, "referencias_invalidas" -> 0, "ids_repetidos" -> false, "eventos_invalidos" -> false, "identidad_logica_conflictiva" -> false))
    val identidad_valida = col("matchID").isNotNull && length(trim(col("matchID"))) > 0 && col("roundNumber").isNotNull && col("overtimeRoundNumber").isNotNull && !col("identidad_logica_conflictiva")
    val resultado_valido = identidad_valida && col("numero_equipos") === 2 && col("ganadores") === 1 && col("perdedores") === 1 && col("ataques") === 1 && col("defensas") === 1 && col("marcadores_invalidos") === 0
    val controles = controles_llenos.withColumn("apto_resultados", resultado_valido).withColumn("apto_composiciones", resultado_valido && col("equipos_sin_cinco") === 0 && col("equipos_operadores_invalidos") === 0 && col("participaciones_invalidas") === 0 && col("referencias_invalidas") === 0).withColumn("apto_mapa_zona", resultado_valido && col("mapa_id").isNotNull && col("site").isNotNull && length(trim(col("site"))) > 0)
    val reglas: Seq[(String, String, Column)] = Seq(
      ("DQ-002", "CRITICA", col("matchID").isNull || length(trim(col("matchID"))) === 0),
      ("DQ-003", "CRITICA", col("roundNumber").isNull || col("overtimeRoundNumber").isNull),
      ("INC-006", "CRITICA", col("identidad_logica_conflictiva")),
      ("DQ-004", "CRITICA", col("numero_equipos") =!= 2),
      ("DQ-005", "CRITICA", col("numero_equipos") =!= 2 || col("equipos_sin_cinco") > 0),
      ("DQ-006", "CRITICA", col("ganadores") =!= 1 || col("perdedores") =!= 1),
      ("DQ-007", "CRITICA", col("numero_equipos") =!= 2 || col("equipos_operadores_invalidos") > 0),
      ("DQ-008", "ADVERTENCIA", col("site").isNull || length(trim(col("site"))) === 0),
      ("DQ-009", "ADVERTENCIA", col("cantidad_eventos").isNull || col("cantidad_eventos") <= 0),
      ("DQ-010", "ADVERTENCIA", col("ids_repetidos")),
      ("EVENTO_INCOHERENTE", "ADVERTENCIA", col("eventos_invalidos")),
      ("DQ-011", "CRITICA", col("marcadores_invalidos") > 0),
      ("ROLES_INVALIDOS", "CRITICA", col("ataques") =!= 1 || col("defensas") =!= 1),
      ("INTEGRIDAD_EQUIPO", "CRITICA", col("referencias_invalidas") > 0),
      ("PARTICIPACION_NO_UNICA", "CRITICA", col("participaciones_invalidas") > 0))
    val incidencias = reglas.map { case (codigo, gravedad, condicion) => controles.where(condicion).select(col("sha256_rec"), lit(codigo).as("regla"), lit("ronda").as("entidad"), lit(gravedad).as("gravedad")) }.reduce(_.unionByName(_))
    val rondas = controles.select("sha256_rec", "matchID", "roundNumber", "overtimeRoundNumber", "timestamp", "gameVersion", "codeVersion", "mapa_id", "mapa", "site", "cantidad_eventos", "identidad_logica_conflictiva", "apto_resultados", "apto_composiciones", "apto_mapa_zona")
    Map("metadatos_partida_replay" -> metadatos, "partidas" -> consolidar_partidas(rondas), "rondas" -> rondas, "equipos_ronda" -> equipos, "jugadores_ronda" -> jugadores, "eventos" -> eventos, "incidencias_calidad" -> incidencias)
  }
  def consolidar_partidas(rondas: DataFrame): DataFrame = {
    val validas = rondas.where(col("matchID").isNotNull && (length(trim(col("matchID"))) > 0))
    val clave_ronda = when(col("roundNumber").isNotNull && col("overtimeRoundNumber").isNotNull, struct(col("roundNumber"), col("overtimeRoundNumber")))
    val resumen = validas.groupBy("matchID").agg(
      count(lit(1)).as("rondas_fisicas"), countDistinct(clave_ronda).as("rondas_logicas_distintas"), min("roundNumber").as("primera_ronda_observada"), max("roundNumber").as("ultima_ronda_observada"),
      sort_array(collect_set(col("roundNumber"))).as("numeros_ronda_observados"), sort_array(collect_set(col("overtimeRoundNumber"))).as("prorrogas_observadas"),
      sum(when(col("overtimeRoundNumber").isNull, 1).otherwise(0)).as("rondas_sin_dato_prorroga"), sum(when(col("roundNumber").isNull, 1).otherwise(0)).as("rondas_sin_numero"),
      sum(when(col("identidad_logica_conflictiva"), 1).otherwise(0)).as("rondas_con_colision"), sum(when(col("apto_resultados"), 1).otherwise(0)).as("rondas_aptas_resultados"), sum(when(col("apto_composiciones"), 1).otherwise(0)).as("rondas_aptas_composiciones"), sum(when(col("apto_mapa_zona"), 1).otherwise(0)).as("rondas_aptas_mapa_zona"),
      sort_array(collect_set(col("mapa_id"))).as("mapas_id_observados"), sort_array(collect_set(col("mapa"))).as("mapas_observados"), sort_array(collect_set(col("gameVersion"))).as("versiones_juego_observadas"), sort_array(collect_set(col("codeVersion"))).as("versiones_codigo_observadas"),
      sum(when(col("mapa_id").isNull, 1).otherwise(0)).as("rondas_sin_mapa_id"), sum(when(col("mapa").isNull, 1).otherwise(0)).as("rondas_sin_mapa"))
    resumen.withColumn("mapa_id", when((size(col("mapas_id_observados")) === 1) && (col("rondas_sin_mapa_id") === 0), element_at(col("mapas_id_observados"), 1)))
      .withColumn("mapa", when((size(col("mapas_observados")) === 1) && (col("rondas_sin_mapa") === 0), element_at(col("mapas_observados"), 1)))
      .withColumn("mapa_id_consistente", (size(col("mapas_id_observados")) === 1) && (col("rondas_sin_mapa_id") === 0))
      .withColumn("mapa_consistente", (size(col("mapas_observados")) === 1) && (col("rondas_sin_mapa") === 0))
      .withColumn("cobertura_completa_acreditada", lit(null).cast("boolean"))
  }

  def main(args: Array[String]): Unit = {
    require(args.length == 1, "Debe indicarse la versión Delta de Bronze")
    val version = args(0).toLong
    require(version >= 0, "Versión Bronze inválida")
    val spark = SparkSession.builder.appName("six-silver-scala").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try {
      val bronze = spark.read.format("delta").option("versionAsOf", version).load("/opt/six/data/bronze/replays_raw")
      require(bronze.limit(1).count() > 0, "Bronze vacío; se conserva Silver")
      require(bronze.where(col("sha256_rec").isNull).limit(1).count() == 0 && bronze.groupBy("sha256_rec").count().where(col("count") > 1).limit(1).count() == 0, "Claves Bronze nulas o duplicadas")
      val entidades = transformar(bronze)
      val tablas = Seq("metadatos_partida_replay" -> Seq("sha256_rec"), "partidas" -> Seq("matchID"), "rondas" -> Seq("sha256_rec"), "equipos_ronda" -> Seq("sha256_rec", "indice_equipo"), "jugadores_ronda" -> Seq("sha256_rec", "indice_jugador"), "eventos" -> Seq("sha256_rec", "indice_evento"), "incidencias_calidad" -> Seq("sha256_rec", "regla"))
      // Comprobar antes de escribir las dos tablas cuya migración requiere atención explícita.
      for (nombre <- Seq("partidas", "metadatos_partida_replay")) {
        val ruta = s"/opt/six/data/silver/$nombre"
        if (org.apache.hadoop.fs.FileSystem.get(spark.sparkContext.hadoopConfiguration).exists(new org.apache.hadoop.fs.Path(s"$ruta/_delta_log"))) {
          val existente = spark.read.format("delta").load(ruta).schema.fields.map(c => (c.name, c.dataType.simpleString)).toSeq
          val esperado = entidades(nombre).schema.fields.map(c => (c.name, c.dataType.simpleString)).toSeq
          require(existente == esperado, s"Esquema incompatible en $ruta")
        }
      }
      for ((nombre, claves) <- tablas) {
        val ruta = s"/opt/six/data/silver/$nombre"
        val fs = org.apache.hadoop.fs.FileSystem.get(spark.sparkContext.hadoopConfiguration)
        if (!fs.exists(new org.apache.hadoop.fs.Path(s"$ruta/_delta_log"))) entidades(nombre).limit(0).write.format("delta").save(ruta)
        entidades(nombre).createOrReplaceTempView("entrada_silver")
        val condicion = claves.map(c => s"d.`$c` = e.`$c`").mkString(" AND ")
        val borrar = if (nombre == "incidencias_calidad") "WHEN NOT MATCHED BY SOURCE THEN DELETE" else ""
        spark.sql(s"MERGE INTO delta.`$ruta` d USING entrada_silver e ON $condicion WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT * $borrar")
        println(s"SILVER_TABLA_COMPLETADA $nombre VERSION_BRONZE $version")
      }
    } finally spark.stop()
  }
}
