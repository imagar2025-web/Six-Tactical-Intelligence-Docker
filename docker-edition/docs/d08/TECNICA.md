# D08 — Coordinación automática y serving PostgreSQL

## Alcance y arquitectura

La implementación parte de `b0a7117`. El alcance aprobado comprende coordinación local, PostgreSQL y consultas Power BI; conserva las transformaciones D05.1, D06 y D07. No incorpora FastAPI, frontend, servicios cloud ni acceso al socket Docker. La dependencia `psycopg2-binary==2.9.10` proporciona transacciones y adaptación segura de parámetros PostgreSQL dentro de la imagen del coordinador.

Bronze mantiene Structured Streaming continuo. Silver procesa un snapshot completo en Scala; Gold ejecuta Scala y Spark SQL. El coordinador invoca los scripts existentes como subprocesos, con drivers accesibles mediante el DNS `coordinador`. Dos workers aportan cuatro cores: uno queda reservado por el límite de Bronze y hasta tres se utilizan en cada aplicación batch secuencial. Los recursos físicos y el tiempo del batch limitan la latencia; no existe garantía de tiempo real para Gold.

## Secuencia y recuperación

El servicio sondea los commits locales de `bronze/replays_raw/_delta_log`. Una versión superior a la última publicada inicia una ejecución. La lectura Delta `versionAsOf` exporta los datos confirmados; una tabla vacía se rechaza. Los commits raw proceden de la validación del manifiesto y del contrato D05. La reconciliación del control Bronze puede completarse después del commit raw.

Un bloqueo `flock` del volumen y otro advisory de sesión PostgreSQL impiden dos coordinadores simultáneos. Los scripts manuales Silver y Gold comprueban el mismo bloqueo y rechazan la ejecución durante la coordinación. La variable interna SIX_COORDINADO solamente se establece dentro del proceso del coordinador para sus subprocesos. Cada script debe terminar correctamente antes de registrar las versiones actuales de sus tablas. Las siete versiones Silver se pasan individualmente a Gold; las dieciséis versiones Gold se fijan individualmente para exportación. No se presupone igualdad entre versiones. El almacenamiento local conserva los logs Delta; no ejecutar VACUUM o eliminar historial requerido.

Los artefactos quedan en `/opt/six/data/coordinador/<id>/`: petición de versiones, versiones completadas, esquemas, JSONL y log Spark. El estado consultable reside en `operacion.ejecuciones` y `operacion.replays`. Se distinguen extracción, confirmación Bronze, Silver, Gold, publicación y error. El manifiesto de ingesta sigue siendo la fuente de extracción. El estado de una ejecución interrumpida pasa a ERROR al reiniciar. Se reintenta desde el último snapshot Bronze pendiente; se permiten nuevas versiones Silver/Gold como consecuencia del reintento. Los datos publicados se conservan hasta el siguiente commit PostgreSQL correcto.

La última ejecución PUBLICADO determina el avance persistente; no se depende de memoria del proceso. Un REC duplicado que no produzca un commit raw nuevo no inicia un batch. La recuperación de la base requiere conservar también el volumen PostgreSQL. Un error de conexión que invalide la sesión provoca reinicio mediante Compose.

## Publicación y tipos

La lectura reproducible se implementa en [instantanea.py](../../scripts/coordinador/instantanea.py):

```python
tabla = spark.read.format('delta').option('versionAsOf', version).load(str(base / nombre))
```

La opción fija el snapshot de cada objeto. El [servicio](../../scripts/coordinador/servicio.py) prepara los argumentos Gold a partir del mapa de versiones Silver:

```python
argumentos = [str(versiones['silver/' + nombre]) for nombre in SILVER]
```

Se utiliza un mapa explícito porque el historial transaccional pertenece a cada tabla Delta y puede avanzar de manera independiente.

Las tablas `gold` conservan nombres de campos, granularidades y valores. Se mantienen bigint, integer, boolean, real, double precision, numeric con precisión/escala, texto, fechas y timestamps; los tipos complejos se representan en JSONB, conservando orden, elementos y nulos de los arrays. El esquema Delta de cada exportación queda preservado como evidencia. Las claves lógicas son las de la validación D07 y se garantizan mediante índices únicos `NULLS NOT DISTINCT`, conservando los nulos admitidos en marts.

La publicación utiliza una sola conexión y transacción para los dieciséis DELETE/INSERT, las cinco vistas y el estado PUBLICADO. Los valores se parametrizan; no se interpolan datos en SQL. Se contrastan los recuentos insertados. Un fallo revierte toda la transacción y conserva las tablas anteriores. Se mantienen los objetos para no romper dependencias BI. MVCC permite que cada consulta observe datos confirmados. Varias consultas Power BI separadas pueden atravesar dos publicaciones; una lectura multipaso que requiera un mismo snapshot debe emplear una transacción REPEATABLE READ.

Referencias oficiales: [índices únicos PostgreSQL 17](https://www.postgresql.org/docs/17/indexes-unique.html) e [aislamiento transaccional](https://www.postgresql.org/docs/17/transaction-iso.html).

## Power BI Desktop

Seleccionar Obtener datos → PostgreSQL → servidor `127.0.0.1:15432`, base `six_tactical`, modo DirectQuery y autenticación de base de datos. El usuario configurado es `six`; obtener la contraseña de `.env` local, excluido de Git. Esta credencial es administrativa del entorno local; una cuenta BI de solo lectura queda recomendada antes de ampliar el acceso. El puerto solamente escucha en loopback.

Las tablas Gold comprenden seis dimensiones (`dim_partida`, `dim_mapa`, `dim_zona`, `dim_operador`, `dim_equipo`, `dim_lado`), cuatro hechos (`fact_ronda`, `fact_ronda_equipo`, `fact_jugador_ronda`, `fact_composicion_ronda`) y seis marts (`mart_composiciones`, `mart_composiciones_mapa`, `mart_composiciones_zona`, `mart_equipos`, `mart_operadores`, `mart_cobertura_calidad`). El [esquema exportado](esquema_postgres.json) recoge los tipos reales. Consultar tipos y claves reales mediante [inspeccionar.sql](../../scripts/postgres/inspeccionar.sql).

Las cinco consultas de `09_consultas_dashboard.ipynb` se conservan en [scripts/postgres](../../scripts/postgres), adaptadas al esquema PostgreSQL. La consulta 03 sustituye las funciones Spark de arrays/mapas por expansión JSONB y agregación ordenada; conserva el cálculo de victorias, derrotas y win_rate. Los arrays pueden mostrarse como texto mediante `operadores::text` y `nombres_operadores::text` en una consulta de consumo.

| Vista | Contenido | Consulta de consumo |
|---|---|---|
| `bi.dashboard_01` | Indicadores principales | `SELECT * FROM bi.dashboard_01` |
| `bi.dashboard_02` | Cobertura y calidad por mapa | `SELECT * FROM bi.dashboard_02` |
| `bi.dashboard_03` | Composiciones, mapa, zona y operadores | `SELECT lado,mapa_id,mapa,site,operadores::text,observaciones,victorias,derrotas,win_rate,nombres_operadores::text FROM bi.dashboard_03` |
| `bi.dashboard_04` | Rendimiento y selección de operadores | `SELECT * FROM bi.dashboard_04` |
| `bi.dashboard_05` | Rendimiento de equipos por lado | `SELECT * FROM bi.dashboard_05` |

Consumir las vistas directamente o emplear esas consultas en las opciones avanzadas del conector. No promediar win_rate o pick_rate entre grupos: conservar los denominadores y métricas existentes. La configuración interactiva del informe en Power BI queda pendiente de trabajo humano.

## Operación

Desde `docker-edition`, definir `.env` a partir de `.env.example` con una contraseña local no vacía. Construir primero la imagen base y después el coordinador:

```powershell
docker compose build master
docker compose build coordinador
docker compose up -d
docker compose logs -f coordinador
docker compose exec -T postgres psql -U six -d six_tactical -c "SELECT id,version_bronze,estado,error FROM operacion.ejecuciones ORDER BY inicio"
```

El volumen `six-d05-prueba1_datos` es externo y se conserva junto con sus checkpoints. PostgreSQL utiliza `six-d05-prueba1_postgres`. No ejecutar `down -v`, prune ni borrar volúmenes. El reinicio normal del coordinador conserva el avance. Las credenciales de inicialización no cambian una contraseña de un volumen PostgreSQL ya creado.

## Evidencia y correspondencia DP-750

La fase demuestra procesamiento híbrido, snapshots Delta, coordinación secuencial, persistencia, observabilidad y serving SQL. No acredita ejecución en Databricks ni sustituye las evidencias del enunciado DP-750. Las validaciones y limitaciones reales se registran en VALIDATION.md. No se repiten las suites D05–D07.

Capturas recomendadas, pendientes: D08-01, servicios y cores (`docker compose ps`, coordinación); D08-02, estados y versiones (`operacion.ejecuciones`, trazabilidad); D08-03, vistas y resultados SQL (serving); D08-04, conexión DirectQuery (BI). Ubicación prevista: `../assets/screenshots/d08-01-servicios.png`, `d08-02-estados.png`, `d08-03-serving.png`, `d08-04-directquery.png`. No se han generado capturas.
