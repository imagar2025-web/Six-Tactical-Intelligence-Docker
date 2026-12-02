# Operación de Docker Edition

## Requisitos y modos de instalación

Se requiere Windows con Docker Desktop y Compose, memoria y CPU disponibles para Spark y PostgreSQL, y acceso a los registros de imágenes y paquetes durante la primera construcción. Power BI Desktop es opcional y se conecta desde Windows. El repositorio incluye un volumen de datos externo por nombre para proteger los datos existentes.

**Entorno existente:** desde `docker-edition`, revisar `.env` local, conservar las contraseñas actuales, y construir e iniciar los servicios web sin reconstruir Spark:

```powershell
docker compose build backend frontend
docker compose up -d permisos-api backend frontend
docker compose ps
```

**Instalación limpia de infraestructura:** crear `.env` a partir de `.env.example`, generar contraseñas no vacías para PostgreSQL y el usuario API, construir e iniciar con `docker compose build` y `docker compose up -d`. La configuración declara como externo `six-d05-prueba1_datos`, por lo que dicho volumen debe existir. PostgreSQL usa un volumen propio. Una instalación vacía necesita importar datos de origen y ejecutar el pipeline; no se deben copiar secretos al repositorio.

Variables principales: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `SIX_API_DB_PASSWORD`, `SIX_MAX_REC_BYTES`, `SIX_API_PORT`, `SIX_WEB_PORT` y `SIX_POSTGRES_PORT`. Los puertos web, API y PostgreSQL predeterminados son 18080, 18000 y 15432 y se enlazan a `127.0.0.1`. Consultar `.env.example` para la plantilla sin credenciales.

## URLs y carga de archivos

- Aplicación: `http://127.0.0.1:18080`.
- Documentación interactiva de FastAPI: `http://127.0.0.1:18000/docs`.
- PostgreSQL para Power BI: host `127.0.0.1`, puerto `15432`, base `six_tactical`; las credenciales se obtienen del `.env` local.
- Spark Master: `http://127.0.0.1:19180`.

En **Import Replays**, seleccionar varios archivos o arrastrarlos al área de carga. El endpoint `POST /api/replays/upload` admite varios campos `files`; cada archivo devuelve su propio estado. Las respuestas `received`, `duplicate` y `error` describen recepción. El estado de extracción lo determina el servicio de ingesta; los estados Bronze, Silver, Gold y publicación los registra el coordinador. La aceptación HTTP no asegura que el contenido pueda analizarse como replay.

La API valida extensión, nombre, tamaño máximo, archivo vacío e integridad SHA-256. El archivo temporal se publica con la rutina atómica existente. Una carga repetida por contenido se identifica como duplicada; un nombre ya usado no se reemplaza.

## Seguimiento y consumo BI

**Processing** consulta las etapas y errores de `operacion.replays` y las ejecuciones en `operacion.ejecuciones`. **Overview** consulta `bi.dashboard_01`, la fuente de sus cinco indicadores. Las páginas Vue solicitan cambios cada 15 segundos.

En Power BI Desktop, usar **Get data → PostgreSQL database**, servidor `127.0.0.1:15432`, base `six_tactical` y modo **DirectQuery**. Elegir autenticación de base de datos. Consumir las cinco vistas `bi.dashboard_01`–`bi.dashboard_05`. Los nombres de páginas del proyecto Power BI y sus consultas se explican en [LEEME.md](../Six_Tactical_Intelligence_PowerBI/LEEME.md). El proyecto Power BI está separado; la documentación no afirma que Desktop haya validado conexiones, credenciales o visuales.

## Detención y recuperación

Para detener servicios manteniendo almacenamiento:

```powershell
docker compose stop frontend backend coordinador bronze ingestion worker-1 worker-2 master postgres
```

Para volver a iniciar, usar `docker compose up -d`. No ejecutar `docker compose down -v`, `docker volume prune` ni borrar directorios del volumen. `docker compose down` sin `-v` conserva volúmenes, pero `stop` deja más explícita la preservación del entorno.

Si una etapa no progresa, consultar `docker compose ps`, `docker compose logs --tail 200 ingestion bronze coordinador backend postgres` y las tablas `operacion.ejecuciones`/`operacion.replays`. Una ejecución interrumpida puede figurar ERROR y ser reintentada por el coordinador al detectar que Bronze sigue por delante de la última publicación. FastAPI puede aceptar archivos mientras el análisis está en curso; los indicadores muestran el último commit correcto hasta publicar el siguiente.

Si un contenedor sale, revisar su log y la capacidad del host antes de recrearlo. Mantener el volumen de datos con checkpoints y el volumen PostgreSQL; conservar también la `.env` local de forma protegida, ya que las credenciales de inicialización no rotan automáticamente un usuario de un volumen ya creado. No eliminar los REC originales ni checkpoints durante recuperación.

## Capturas

Las capturas definitivas de cinco páginas web y de Power BI se integrarán después de la demostración D10. No se incluyen aquí enlaces a archivos aún inexistentes.
