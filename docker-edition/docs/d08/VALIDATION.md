# Validación D08 — 2 de diciembre de 2026

## Alcance ejecutado

Se utilizó el proyecto `six-d05-prueba1`, conservando `six-d05-prueba1_datos`, su historial y sus checkpoints. Se construyó la imagen del coordinador y se incorporó PostgreSQL 17 con volumen persistente. El puerto 5432 fue rechazado por Windows; se utilizó 15432 en loopback. No se repitieron las suites completas D05–D07.

## Primera publicación

La ejecución `4612fe37240d46518c11a81ce4d0620a` publicó Bronze 2, siete versiones Silver 4 y dieciséis versiones Gold 2. Cada versión se seleccionó por tabla. PostgreSQL confirmó:

| Objeto | Filas |
|---|---:|
| dim_partida | 1 |
| dim_mapa | 1 |
| dim_zona | 1 |
| dim_operador | 17 |
| dim_equipo | 2 |
| dim_lado | 2 |
| fact_ronda | 2 |
| fact_ronda_equipo | 4 |
| fact_jugador_ronda | 20 |
| fact_composicion_ronda | 2 |
| mart_composiciones | 2 |
| mart_composiciones_mapa | 2 |
| mart_composiciones_zona | 2 |
| mart_equipos | 2 |
| mart_operadores | 17 |
| mart_cobertura_calidad | 1 |

La consulta de cobertura devolvió BankY10, 2 rondas, 1 apta para resultados, 1 apta para composiciones, 1 apta para mapa/zona y 4 incidencias, coincidentes con la evidencia D07. Las cinco vistas fueron consultables. Dos replays quedaron PUBLICADO.

## Transacción y recuperación

Se ejecutó `scripts/coordinador/validar_publicacion.py`: después de cargar los dieciséis objetos se inyectó una columna inexistente en la quinta vista. PostgreSQL revirtió la transacción; los indicadores y el estado PUBLICADO permanecieron iguales. Resultado: `ROLLBACK_TARDIO_CORRECTO; CINCO_VISTAS_CONSULTABLES`.

El coordinador se detuvo de forma ordenada y se recreó con Compose. La ejecución publicada permaneció en PostgreSQL y el siguiente ciclo seleccionó Bronze 3 con identificador `623f9b6c2c8a41db95ea5aca9de80cfe`. La ejecución manual de Silver durante la coordinación fue rechazada mediante flock con el mensaje `Coordinador activo; ejecución manual rechazada`.

## Nuevo REC y repetición

Se introdujo `Match-2026-08-04_14-15-12-3528-R03.rec` como `d08_r03.rec` mediante `publicar_rec.ps1`. La ingesta publicó el evento SHA-256 `7a8e209f4788b2c36a2ed5b4f80a073cb5dfc5882ee7ea94eef5722edad6b6c5`; Bronze recibió una entrada validada y creó la versión 3. La repetición con el mismo nombre fue rechazada por la protección existente de D04 (`FileExistsError`); no se sobrescribió el REC. Se entregó el mismo contenido como `d08_r03_repetido.rec` para comprobar la deduplicación por SHA-256. La ejecución 623f9b6c2c8a41db95ea5aca9de80cfe terminó PUBLICADO: Bronze 3, siete versiones Silver 5 y dieciséis versiones Gold 3. Los indicadores pasaron a 2 partidas, 3 rondas, 1 mapa, 2 equipos y 4 composiciones válidas. La cobertura mostró 3 rondas, 2 aptas para cada una de las tres capacidades y 4 incidencias. Los tres replays quedaron con Bronze CONFIRMADO, Silver/Gold COMPLETADO y publicación PUBLICADO, sin errores. La copia por SHA-256 no produjo una tercera ejecución ni otro commit raw. Tras recrear otra vez el coordinador se conservaron exactamente las dos ejecuciones publicadas. Las evidencias SQL constan en [resultado-final.txt](evidencias/resultado-final.txt).

## Comprobaciones y límites

El análisis sintáctico Python mediante `ast.parse` terminó correctamente. `git diff --check` terminó sin errores de formato; Git advirtió de la conversión LF/CRLF en archivos existentes. `git check-ignore` confirmó la exclusión de `.env`. Un intento anterior de compileall no pudo crear caché en el montaje de solo lectura y fue sustituido por el análisis sin escritura.

El [esquema real exportado](esquema_postgres.json) registra campos, tipos y nulabilidad. No se validó la interfaz Power BI Desktop ni una caída abrupta de Docker durante el commit. El rollback tardío y el reinicio ordenado constituyen las pruebas acotadas de esta entrega. La latencia observada corresponde a un entorno local con cuatro cores de workers; no es una prueba de carga.

Se retiraron únicamente los tres contenedores temporales detenidos `six-d051-final-bronze-run-c4573221932b`, `six-d051-final-bronze-run-58fb0316d3b0` y `six-d051-sintetico-bronze-run-341338e902a4`. Se conservaron sus últimas 200 líneas de logs en [evidencias](evidencias). No se eliminaron imágenes, volúmenes ni checkpoints.

Durante la revisión se corrigió la actualización de la marca Bronze de un replay previamente registrado desde el manifiesto. El arranque reconcilia esa marca para publicaciones confirmadas; el estado final de los tres replays se comprobó directamente en PostgreSQL. No se modificaron las transformaciones.
