# Demostración reproducible

La demostración utiliza archivos REC propios válidos y un entorno Docker local. Los valores dependen del contenido previamente publicado. La instalación limpia no se ha verificado integralmente en otro equipo.

## Preparación

Instalar Docker Desktop con Compose, iniciar Docker Desktop y reservar recursos suficientes para Spark, PostgreSQL y el navegador. Instalar Power BI Desktop compatible con PBIP/PBIR/TMDL. Mantener la estructura `docker-edition/` y `R6-Tactical-Intelligence/src/` del repositorio.

Para un entorno nuevo, desde PowerShell y desde `docker-edition`, copiar `.env.example` a `.env` y establecer contraseñas locales no vacías para `POSTGRES_PASSWORD` y `SIX_API_DB_PASSWORD`. No compartir el archivo. El volumen de datos es externo y Compose no lo crea automáticamente:

```powershell
Copy-Item .env.example .env
# Editar .env y establecer las dos contraseñas.
docker volume create six-d05-prueba1_datos
docker compose build master
docker compose build coordinador
docker compose build ingestion backend frontend
docker compose up -d master worker-1 worker-2 postgres ingestion bronze coordinador
```

La imagen de ingesta descarga el código del parser r6-dissect en el commit fijado en `Dockerfile.ingestion`, comprueba el commit, verifica módulos Go y compila el ejecutable. Se necesita conectividad a los registros de imágenes, GitHub, Maven, Go, npm y PyPI. El volumen vacío no contiene replays ni tablas de serving; el primer REC debe procesarse antes de arrancar `permisos-api`, que requiere las tablas y vistas creadas por el coordinador. La publicación inicial de REC puede hacerse con el servicio de ingesta:

```powershell
.\publicar_rec.ps1 -Ruta "C:\ruta\propia\replay.rec" -Nombre replay_inicial.rec
```

Esperar a que `docker compose logs coordinador` registre publicación. Después arrancar la API y web:

```powershell
docker compose up -d permisos-api backend frontend
docker compose ps
```

En un entorno previamente inicializado, conservar los volúmenes y credenciales existentes y usar `docker compose up -d`; no crear ni borrar volúmenes por rutina. Cambiar `.env` no cambia automáticamente la contraseña almacenada en PostgreSQL.

## Aplicación y Power BI

Abrir `http://127.0.0.1:18080` y comprobar Overview, Import Replays, Processing y System Status. Las consultas de la SPA se repiten cada 15 segundos. En Power BI Desktop abrir `Six_Tactical_Intelligence_PowerBI/SixTactical.pbip` y conservar sus carpetas Report y SemanticModel. En la configuración de origen seleccionar autenticación de base de datos e introducir las credenciales locales para `localhost:15432`, base `six_tactical`. Revisar DirectQuery en las tablas y configurar la actualización de página, si está disponible en la versión instalada, cada 10 segundos. Comprobar que las cinco páginas muestran los datos publicados. Las opciones y permisos pueden variar según Power BI Desktop.

## Ejecución

Anotar los cinco indicadores y la última ejecución. En Import Replays cargar un REC válido propio cuyo SHA-256 no haya sido procesado. Seguir extracción, Bronze, Silver, Gold y publicación en Processing. Confirmar PUBLICADO y comparar Overview con el informe Power BI. La publicación es asíncrona; esperar al commit de PostgreSQL. Reintentar el mismo archivo y comprobar que la API informa `duplicate`, sin asumir que una copia con otro nombre sea un replay nuevo.

Para consultar el estado sin modificarlo:

```powershell
docker compose exec -T postgres psql -U six -d six_tactical -c "SELECT id,version_bronze,estado,inicio,fin,error FROM operacion.ejecuciones ORDER BY inicio DESC"
docker compose exec -T postgres psql -U six -d six_tactical -c "SELECT * FROM bi.dashboard_01"
```

Ajustar usuario y base si se configuraron valores distintos. Para detener preservando datos y checkpoints: `docker compose stop`. No usar `down -v` ni eliminar volúmenes. No se incluyen grabaciones REC: deben aportarse archivos propios cuya utilización esté autorizada.
