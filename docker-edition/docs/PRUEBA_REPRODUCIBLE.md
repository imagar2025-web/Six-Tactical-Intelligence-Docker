# Protocolo de prueba reproducible

Este protocolo distingue las expectativas para una ejecución nueva de las observaciones históricas. Se requieren los servicios operativos, un REC válido propio aún no procesado y acceso local a Power BI Desktop. No se requiere vídeo.

## Disponibilidad

Abrir la aplicación y consultar `/api/health`. Se espera API y PostgreSQL disponibles; la última ejecución no prueba por sí sola la actividad de cada contenedor. Comprobar `docker compose ps` y los registros correspondientes. D09 acreditó respuestas HTTP correctas; no se acreditó una prueba de carga.

![Vue D09: 04-status](<assets/screenshots/d09-04-status.png>)
*System Status D09: API Available, PostgreSQL available y última ejecución Published; no prueba la actividad de todos los contenedores.*

## Recepción y duplicados

Seleccionar uno o varios REC válidos en Import Replays. Se espera un resultado individual `received` para contenido nuevo, `duplicate` para contenido ya registrado y `error` para nombre inválido, extensión incorrecta, archivo vacío o tamaño superior al límite. D09 observó esos resultados, incluido traversal, duplicado y límite mediante prueba directa. La detección de duplicados de D10 desde el navegador no se acreditó expresamente.

![Vue D09: 02-import](<assets/screenshots/d09-02-import.png>)
*Import Replays D09: selector y zona de arrastre vacíos; no acredita recepción ni detección de duplicados.*

## Pipeline y serving

Anotar indicadores y versiones. Cargar un REC nuevo y seguir Processing hasta PUBLICADO. Consultar, con usuario y base configurados:

```sql
SELECT id, version_bronze, estado, inicio, fin, error
FROM operacion.ejecuciones ORDER BY inicio DESC;
SELECT sha256_rec, extraccion, bronze, silver, gold, publicacion, error
FROM operacion.replays ORDER BY sha256_rec;
SELECT * FROM bi.dashboard_01;
SELECT * FROM bi.dashboard_02;
```

Se acepta cuando el replay esté PUBLICADO sin error y PostgreSQL muestre una publicación completa coherente con los datos aportados. Los indicadores concretos no son universales: una ronda puede ser no apta o pertenecer a una partida ya conocida. Hasta la confirmación transaccional se espera el último resultado correcto. Repetir el mismo contenido y verificar que no aparece otra ejecución analítica innecesaria.

![Vue D09: 03-processing](<assets/screenshots/d09-03-processing.png>)
*Processing D09: cuatro replays con etapas completadas o publicadas; tres ejecuciones Published y versión Bronze más reciente 4. No muestra procesamiento D10 en curso.*

![Vue D09: 01-overview](<assets/screenshots/d09-01-overview.png>)
*Overview D09: 2 partidas, 4 rondas, 1 mapa, 2 equipos y 6 composiciones válidas; tres ejecuciones Published.*

## Resultados históricos de demostración

El 2 de diciembre de 2026 se reportó una demostración con `Match-2026-04-17_19-29-41-21756-R01.rec`: los indicadores pasaron de 2 a 3 partidas, 4 a 5 rondas, 1 a 2 mapas, 2 a 4 equipos y 6 a 8 composiciones válidas; Bronze pasó de versión 4 a 5 y las ejecuciones publicadas de 3 a 4. Se observaron KafeDostoyevskyY10, SHIFTERS y TWISTED MINDS. Dos workers estaban activos; Bronze tenía un core y batch tres. Silver y Gold duraron aproximadamente 1,5 minutos cada uno y el recorrido integral 5–6 minutos; son observaciones, no un benchmark.

Se reportó que las cinco páginas Power BI abrieron con datos reales y que Vue y Power BI mostraron los indicadores finales. Vue estaba configurado para polling de 15 segundos y Power BI para actualización de 10 segundos; no se confirmó expresamente ausencia de refresco manual. D08 acreditó rollback PostgreSQL y reinicio ordenado; D06/D07 compararon la muestra R01/R02, no todos los casos posibles.

Las capturas originales de Power BI D10, recepción D10, procesamiento D10 en curso, Spark concurrente y vistas finales Vue y BI D10 no están disponibles. El [inventario](assets/screenshots/INVENTARIO.md) detalla las ausencias. La instalación limpia no se ha validado integralmente en otro equipo.

## Power BI y cierre

Abrir el PBIP, comprobar credenciales, DirectQuery y las cinco páginas. Comparar indicadores con `bi.dashboard_01`; comprobar las opciones de actualización en la versión de Desktop instalada. Registrar errores reales y evitar atribuir cambios a refresco automático sin observarlos. Detener con `docker compose stop`, conservando volúmenes y checkpoints.

![Vue D09: 05-analytics](<assets/screenshots/d09-05-analytics.png>)
*Analytics D09: instrucciones de conexión y cinco categorías del informe independiente; no es una captura de Power BI.*
