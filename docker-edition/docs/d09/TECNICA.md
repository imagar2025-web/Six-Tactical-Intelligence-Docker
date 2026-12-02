# D09 — Aplicación web local

## Objetivo y arquitectura

La aplicación presenta indicadores publicados y el seguimiento operativo del procesamiento de replays. Vue 3, Vue Router, Composition API y Tailwind generan una SPA en inglés mediante Vite. Nginx sirve los archivos estáticos y redirige `/api` a FastAPI. PostgreSQL continúa como serving layer; Power BI Desktop permanece independiente con DirectQuery. No se modificaron las transformaciones de Bronze, Silver ni Gold.

El frontend ofrece Overview, Import Replays, Processing, Analytics y System Status. Las consultas se actualizan cada 15 segundos mientras la página está abierta. El estado de la API y de PostgreSQL se comprueba por HTTP y mediante una consulta SQL. El estado del pipeline corresponde a la última ejecución registrada, no a una comprobación de vida de cada contenedor. Los mensajes de error originados en el pipeline se muestran sin alterar para conservar su evidencia, por lo que pueden estar en español.

## Recepción y trazabilidad

`POST /api/replays/upload` acepta uno o varios campos `files`. Cada resultado individual contiene nombre, estado y, si se calculó, SHA-256. Se validan nombre simple, extensión `.rec`, tamaño no nulo y límite configurable. Los nombres existentes no se sobrescriben. La comprobación de duplicados consulta el manifiesto y calcula el SHA-256 de los REC existentes; un bloqueo local serializa las cargas de la API. La función existente `ingestion/cargar_rec.py::publicar` vuelve a verificar el hash y publica con enlace atómico sin reemplazo. La aceptación acredita recepción, no validez semántica del replay; la extracción posterior corresponde al parser existente.

```python
publicar(copia, nombre, huella, ENTRADA, TEMPORALES)
```

La respuesta de recepción está disponible inmediatamente; los estados posteriores aparecen cuando D08 incorpora el replay a `operacion.replays`. Un archivo con error previo al registro del manifiesto se refleja en el resultado individual de carga. El estado operativo no inventa progreso: los errores y etapas proceden del coordinador. La detección de duplicados serializa las cargas de esta API, pero no bloquea a otros productores externos que escriban simultáneamente en landing. El procesamiento multiparte se almacena temporalmente antes de aplicar el límite por archivo; Nginx limita además el cuerpo completo a 1024 MiB.

## API y permisos

| Método y ruta | Función |
|---|---|
| `GET /api/health` | Disponibilidad SQL y última ejecución registrada |
| `GET /api/overview` | Indicadores de `bi.dashboard_01` |
| `GET /api/replays` | Etapas y errores de `operacion.replays`, hasta 500 registros |
| `GET /api/executions` | Hasta 100 ejecuciones recientes |
| `POST /api/replays/upload` | Carga individual o múltiple |

Los indicadores proceden exclusivamente de la vista transaccional publicada por D08. Se emplean consultas parametrizadas para límites y una sesión PostgreSQL de solo lectura. El servicio de inicialización `permisos-api` crea el rol `six_api` y concede SELECT únicamente a las dos tablas operativas y la vista de indicadores. El backend se ejecuta con UID 185 para compartir la entrada y no accede al socket Docker. La aplicación está diseñada para uso local sin autenticación; los puertos se enlazan a loopback y no debe exponerse directamente a una red compartida.

## Arranque

En `docker-edition/.env`, conservar las credenciales D08 y definir `SIX_API_DB_PASSWORD` con una contraseña local aleatoria. El archivo está excluido de Git. Las variables opcionales `SIX_API_PORT`, `SIX_WEB_PORT` y `SIX_MAX_REC_BYTES` tienen valores predeterminados 18000, 18080 y 104857600 bytes. `.env.example` documenta los nombres sin contraseñas.

```powershell
docker compose build backend frontend
docker compose up -d permisos-api backend frontend
docker compose ps
```

La interfaz está en `http://127.0.0.1:18080`; FastAPI y su documentación interactiva están en `http://127.0.0.1:18000/docs`. El navegador también accede a la API mediante el proxy de la interfaz. Para la primera instalación es necesario que D08 y sus tablas estén disponibles. La construcción del frontend utiliza `npm ci` con `package-lock.json`; las dependencias Python directas se fijan en `requirements.txt`.

## Validación y límites

La evidencia de ejecución y los recuentos están en [VALIDATION.md](VALIDATION.md). No se realizaron capturas intermedias ni se modificó Power BI. La interfaz se comprobó mediante HTTP y compilación; la inspección visual y las capturas definitivas quedan para D10. No se ejecutó una prueba de carga ni se acredita escalado horizontal de la API. Se conservan el volumen `six-d05-prueba1_datos`, PostgreSQL y checkpoints.

Capturas recomendadas para D10, pendientes: D09-01 Overview (`docs/assets/screenshots/d09-01-overview.png`, indicadores publicados), D09-02 Import (`d09-02-import.png`, recepción), D09-03 Processing (`d09-03-processing.png`, trazabilidad) y D09-04 System Status (`d09-04-status.png`, comprobación operativa). Las rutas indicadas son relativas al directorio `docker-edition` y no se han generado archivos de imagen.

La fase ilustra ingesta, trazabilidad, acceso a una capa de serving y consumo analítico; no acredita el uso de servicios Databricks ni sustituye las evidencias del enunciado DP-750.
