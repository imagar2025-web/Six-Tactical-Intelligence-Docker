# Six Tactical Intelligence — Docker Edition

Plataforma local de análisis competitivo para replays de Rainbow Six Siege. Convierte grabaciones REC en información trazable sobre partidas, rondas, equipos, jugadores y composiciones, con controles de calidad que conservan las incertidumbres de la fuente.

El producto está dirigido a analistas y entrenadores competitivos que necesitan explorar resultados y composiciones con una cadena reproducible desde el replay hasta la capa analítica. La edición Docker expresa el flujo de datos con PySpark, Scala, Spark SQL y Delta Lake, y ofrece consultas PostgreSQL para la aplicación web y Power BI Desktop.

## Qué permite

- Recibir y extraer archivos REC mediante el parser existente, conservando el original, su hash y la procedencia.
- Procesar eventos continuamente en Bronze y ejecutar Silver y Gold sobre snapshots versionados.
- Medir calidad y aptitud de resultados, composiciones y análisis por mapa/zona.
- Consultar cinco indicadores y estados de ejecución en una SPA en inglés.
- Consumir los marts y las cinco vistas PostgreSQL desde Power BI Desktop con DirectQuery.

## Arquitectura

```mermaid
flowchart LR
  REC[Archivos REC] --> ING[Servicio de ingesta y parser]
  ING --> JSON[JSON validado]
  JSON --> BRONZE[Bronze · PySpark Structured Streaming]
  BRONZE -->|snapshot Delta confirmado| COORD[Coordinador]
  COORD --> SILVER[Silver · Scala DataFrames]
  SILVER --> GOLD[Gold · Scala y Spark SQL]
  GOLD -->|exportación por versión Delta| TX[Transacción PostgreSQL]
  TX --> PG[(PostgreSQL · gold / bi / operacion)]
  PG --> API[FastAPI]
  API --> WEB[Vue 3 · Vite]
  PG --> PBI[Power BI Desktop · DirectQuery]
```

El clúster Spark Standalone comparte un volumen local persistente. Bronze mantiene su checkpoint y proceso continuo; el coordinador detecta commits Bronze confirmados y ejecuta las aplicaciones batch secuencialmente. PostgreSQL publica los 16 objetos Gold y las vistas de consumo dentro de una transacción. FastAPI lee indicadores y trazabilidad con un rol SQL de solo lectura y escribe nuevas recepciones al volumen mediante la función atómica de ingesta. Power BI consulta PostgreSQL de forma independiente a la aplicación web.

### Tecnologías

| Área | Tecnología |
|---|---|
| Contenedores y clúster | Docker Compose, Spark Standalone |
| Streaming | PySpark Structured Streaming |
| Transformación analítica | Scala DataFrames y Spark SQL |
| Tablas e historial | Delta Lake |
| Serving | PostgreSQL, JSONB para arrays y estructuras |
| API | FastAPI, Python, psycopg2 |
| Aplicación | Vue 3, JavaScript, Vue Router, Tailwind CSS, Vite |
| BI | Power BI Desktop, DirectQuery |

## Instalación y arranque

Se requiere Docker Desktop con Compose, acceso local a las imágenes y dependencias durante la primera construcción, y recursos suficientes para Spark y PostgreSQL. Power BI Desktop se instala y opera por separado en Windows.

Para un entorno ya inicializado, situado en `docker-edition`, definir `.env` a partir de `.env.example`, manteniendo las credenciales de PostgreSQL y asignando `SIX_API_DB_PASSWORD`. Las contraseñas locales no se guardan en el repositorio.

```powershell
docker compose build backend frontend
docker compose up -d permisos-api backend frontend
docker compose ps
```

Para desplegar por primera vez todo el entorno desde cero, crear primero un `.env` con contraseñas locales, luego ejecutar `docker compose build` y `docker compose up -d`. El Compose declara `six-d05-prueba1_datos` como volumen externo: esa instalación requiere que el volumen de datos exista y no inicializa datos académicos por sí sola. Para una base analítica vacía se necesita además preparar y procesar replays conforme a la guía de [operación](docker-edition/docs/OPERACION.md). No eliminar volúmenes durante una reinstalación.

| Servicio | URL local | Uso |
|---|---|---|
| Aplicación Vue | [http://127.0.0.1:18080](http://127.0.0.1:18080) | Overview, importación, pipeline, analytics y estado |
| FastAPI | [http://127.0.0.1:18000/docs](http://127.0.0.1:18000/docs) | API interactiva |
| Spark Master | [http://127.0.0.1:19180](http://127.0.0.1:19180) | Estado del clúster |
| PostgreSQL | `127.0.0.1:15432` | Conexión Power BI Desktop |

Los puertos publicados usan loopback. Las variables configurables y el modo de detener o recuperar el entorno se describen en [OPERACION.md](docker-edition/docs/OPERACION.md).

## Uso de la aplicación

1. Abrir **Import Replays** y arrastrar uno o varios `.rec`, o seleccionarlos desde el explorador. La pantalla muestra el resultado individual de cada archivo.
2. Consultar **Processing** para ver extracción, Bronze, Silver, Gold, publicación y errores que haya registrado el coordinador.
3. En **Overview**, revisar los cinco indicadores del último resultado publicado. Los datos se actualizan por polling periódico.
4. Usar **System Status** para comprobar API, base de datos y última ejecución registrada.
5. En **Analytics**, consultar la guía de conexión a Power BI y el propósito de sus páginas.

### Capturas

Las capturas definitivas de la aplicación se incorporarán cuando estén disponibles:

| Pantalla | Archivo previsto | Estado |
|---|---|---|
| Overview | `docs/assets/screenshots/d09-01-overview.png` | Pendiente de incorporación |
| Import Replays | `docs/assets/screenshots/d09-02-import.png` | Pendiente de incorporación |
| Processing | `docs/assets/screenshots/d09-03-processing.png` | Pendiente de incorporación |
| System Status | `docs/assets/screenshots/d09-04-status.png` | Pendiente de incorporación |
| Analytics | `docs/assets/screenshots/d09-05-analytics.png` | Pendiente de incorporación |

No se crean enlaces a las imágenes hasta que esos archivos existan. Las capturas de Power BI y la demostración integral se reservan para D10.

## Resultados acreditados

D05.1 validó Bronze con R01 y R02 y verificó recuperación de checkpoint entre sesiones. D06 contrastó siete tablas Silver con la referencia PySpark sobre esas grabaciones, sin diferencias observadas. D07 comparó 16 objetos Gold con las consultas de referencia, también sin diferencias en esa muestra. D08 publicó los objetos y cinco vistas PostgreSQL en una transacción y comprobó rollback y reinicio del coordinador.

En D09, `d09_r04.rec` llegó a publicación PostgreSQL. Los indicadores pasaron de 2 partidas, 3 rondas, 1 mapa, 2 equipos y 4 composiciones válidas a 2 partidas, 4 rondas, 1 mapa, 2 equipos y 6 composiciones válidas. La API rechazó un nombre con traversal, un archivo vacío y una extensión incorrecta; identificó contenido duplicado. La revisión visual de las cinco páginas web fue reportada por el usuario; la evidencia visual se incorporará en D10. D10 sigue pendiente de demostración integral con Power BI; D11 documenta esta fase y no se declara cerrada.

## Documentación

- [Arquitectura](docker-edition/docs/ARQUITECTURA.md): capas, procesamiento, snapshots y serving.
- [Databricks y Docker](docker-edition/docs/COMPARATIVA.md): diferencias reales y ejemplos de código.
- [Operación](docker-edition/docs/OPERACION.md): instalación, carga, conexión BI y recuperación.
- [Calidad, seguridad y fiabilidad](docker-edition/docs/FIABILIDAD.md): garantías y límites.
- [Evidencias y roadmap](docker-edition/docs/EVIDENCIAS_ROADMAP.md): resultados, pendientes y evoluciones posibles.
- [Validaciones D05](docker-edition/docs/d05/VALIDATION.md), [D06](docker-edition/docs/d06/VALIDATION.md), [D07](docker-edition/docs/d07/VALIDATION.md), [D08](docker-edition/docs/d08/VALIDATION.md), [D09](docker-edition/docs/d09/VALIDATION.md).
- [Demostración reproducible](docker-edition/docs/DEMOSTRACION.md) y [protocolo de pruebas](docker-edition/docs/PRUEBA_REPRODUCIBLE.md).

## Demostración integral comunicada

El 2 de diciembre de 2026 se observó desde la interfaz web una carga que incrementó los indicadores de 2 a 3 partidas, 4 a 5 rondas, 1 a 2 mapas, 2 a 4 equipos y 6 a 8 composiciones válidas. Las cinco páginas Power BI se abrieron con datos reales mediante DirectQuery. El procesamiento integral observado fue de aproximadamente 5–6 minutos; no es un benchmark. La ausencia de refresco manual no se confirmó expresamente. Detalles y límites en [el protocolo](docker-edition/docs/PRUEBA_REPRODUCIBLE.md).
