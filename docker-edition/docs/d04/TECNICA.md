# Motor de ingesta continuo D04

## Funcionamiento

El servicio usa Python 3.12.10 y compone el motor batch existente. Cada cinco segundos por defecto se explora `landing/rec`, se calculan hashes, se deduplican copias y se procesa el contenido mediante el parser. El motor conserva `ingesta/raw` y `ingesta/manifiesto.json`. El servicio verifica el crudo acreditado y publica un objeto JSON en una línea por hash en `landing/json`. `json_original` se reconstruye desde bytes UTF-8 sin normalizar y su codificación reproduce el SHA-256 registrado. Las rutas `ruta_rec` y `ruta_json` son relativas, respectivamente, a la entrada REC y a `ingesta`.

El productor copia a un temporal fuera de landing y publica con enlace duro en el mismo volumen. Los archivos terminados en `.tmp` no se descubren; un productor externo que escriba directamente un nombre `.rec` incumple el protocolo y puede ser procesado incompleto. La publicación del evento exige registro PROCESADO y hash compatible. Los conflictos no se sobrescriben. La política D04.2 aísla reintentos por contenido; una interrupción puede dejar crudos huérfanos o temporales. No existe atomicidad entre manifiesto, crudo y evento. `flock` requiere un volumen local con semántica compatible. SIGTERM espera el ciclo actual; el parser tiene tiempo límite de 120 segundos.

## Compilación del parser

La imagen multi-stage utiliza `golang:1.27.4-bookworm`, obtiene el commit `dec19fa786a4591b63cb44e12891a51461915557` del remoto, verifica `FETCH_HEAD` y el módulo, descarga y verifica dependencias y compila con `-mod=readonly`. La imagen final incorpora el ejecutable y `/opt/six/bin/metadatos.json` con commit, hash, versión Go, módulo y fuente. El servicio verifica ese hash y la cabecera ELF x86-64 antes de iniciar. El hash histórico `af9419d7892884821d9e3f9a392924b9de055f0e122c625fbe5da9a6b48b25cd` identifica el binario anterior y no se exige para una compilación nueva. Un manifiesto anterior con otro hash se conserva y genera conflicto, sin adopción automática.

Docker Hub lista [Go 1.27.4 Bookworm](https://hub.docker.com/_/golang); se comunicó la construcción real de la imagen, con el commit y hash registrados en [VALIDATION.md](VALIDATION.md). La etiqueta de imagen no está fijada por digest. La imagen no garantiza reproducibilidad binaria entre construcciones.

Desde PowerShell en `docker-edition`:

```powershell
docker compose build --no-cache ingestion
docker compose run --rm --no-deps --entrypoint cat ingestion /opt/six/bin/metadatos.json
docker compose run --rm --no-deps --entrypoint sha256sum ingestion /opt/six/bin/r6-dissect
```

Comparar el SHA-256 mostrado con `sha256_parser` de los metadatos. Antes de usar datos existentes, contrastar los UID/GID del usuario Spark con los del servicio y la propiedad del volumen. El predeterminado es 185:185, configurable con `SIX_INGEST_UID` y `SIX_INGEST_GID`; no se ha validado su compatibilidad.

### Alternativa local si no se puede obtener el commit remoto

Con el clon local y el objeto del commit disponibles, desde `docker-edition` generar un archivo excluido de Git y compilar la alternativa:

```powershell
New-Item -ItemType Directory -Force .\bin | Out-Null
$archivo = Join-Path (Resolve-Path .\bin).Path 'parser-source.tar'
git -C ..\R6-Tactical-Intelligence\poc\tools\parser-source archive --format=tar --output=$archivo dec19fa786a4591b63cb44e12891a51461915557
if ($LASTEXITCODE -ne 0) { throw 'No se pudo exportar el commit' }
$hashArchivo = (Get-FileHash $archivo -Algorithm SHA256).Hash.ToLowerInvariant()
docker build -f Dockerfile.ingestion.local --build-arg ARCHIVO_SHA256=$hashArchivo -t six-tactical-ingestion:3.12.10 .
```

El archivo tar no conserva identidad Git: la atribución al commit depende del comando `git archive` y del repositorio local; el hash comprueba el archivo utilizado, no acredita por sí solo esa atribución. Registrar el hash y la salida real. El tar puede contener código fuente y permanece excluido de Git. Esta alternativa sigue necesitando acceso a imágenes y dependencias Go. Para probarla, usar `validar_d04.ps1 ... -OmitirCompilacion`, pues la opción predeterminada vuelve a construir desde el remoto.

## Ejecución y prueba

Desde PowerShell en `docker-edition`, con imagen construida y permisos compatibles:

```powershell
docker compose build ingestion
docker compose up -d ingestion
.\publicar_rec.ps1 -Ruta 'C:\ruta\ronda.rec' -Nombre 'ronda.rec'
docker compose logs ingestion
```

Para integración aislada, con rutas reales a R01 y R02 de F02:

```powershell
.\validar_d04.ps1 -R01 'C:\ruta\R01.rec' -R02 'C:\ruta\R02.rec'
```

El guion utiliza un proyecto configurable, inicia el servicio antes de introducir los archivos y conserva su volumen. Los marcadores de inicial, reinicio y recuperación y dos hashes se comunicaron en la prueba D04.2; no utilizar un proyecto de prueba preexistente. La validez semántica completa del parser y los límites de recursos siguen pendientes. El conjunto prueba los originales publicados en el volumen; no modifica los archivos fuente. El servicio no publica aplicaciones Spark ni implementa streaming.

La cobertura DP-750 no se acredita sin el enunciado y evidencias pertinentes. Los extractos de terminal deberán conservarse en VALIDATION.md tras ejecutarse; no se requieren capturas de consola.

Antes de usar el volumen D03, inspeccionar sin modificar propietarios:

```powershell
docker compose run --rm --no-deps --entrypoint sh master -c 'id; ls -ldn /opt/six/data /opt/six/data/landing /opt/six/data/landing/rec /opt/six/data/landing/json'
docker compose run --rm --no-deps --entrypoint sh ingestion -c 'id; ls -ldn /opt/six/data /opt/six/data/landing /opt/six/data/landing/rec /opt/six/data/landing/json; test -w /opt/six/data/landing/rec && test -w /opt/six/data/landing/json && echo PERMISOS_LANDING_OK'
```

La segunda orden requiere la imagen construida. Comprobar además que Spark pueda leer los archivos creados por ingesta. `PERMISOS_LANDING_OK` no acredita por sí solo esa lectura ni el directorio `ingesta`.

## Política de errores D04.2

El ciclo conserva el sondeo de cinco segundos. Cada hash pendiente dispone de un máximo de tres intentos por defecto y una espera individual de 60 segundos, configurables con `MAX_INTENTOS` y `ESPERA_ERROR`. El estado se guarda en `ingesta/reintentos.json` antes del intento; una interrupción puede consumir un intento. Los errores desconocidos se clasifican como causa no confirmada, y al agotar intentos se detienen operativamente, sin afirmar invalidez del contenido. Un REC de cero bytes se clasifica como vacío tras un fallo. Otros REC siguen siendo elegibles en el mismo ciclo.

El servicio usa un enlace temporal por archivo para invocar `MotorIngesta` y conserva la ruta relativa original. Al rechazar un contenido, copia los bytes a `quarantine/<sha256>.rec` y registra hash, ruta, motivo, fecha y clasificación en un JSON independiente; los originales no se mueven. Si la cuarentena falla, se vuelve a intentar su copia sin volver a procesar el parser. El manifiesto y los eventos acreditados no se sustituyen. Si existe un registro PROCESADO válido tras una interrupción, se limpia el estado de reintento. Se comunicó la ejecución Linux de estos mecanismos en el volumen de prueba; su comportamiento en otros sistemas de archivos y con otros UID/GID requiere validación específica.

Para autorizar manualmente un nuevo ciclo de intentos, detener solo el servicio de ingesta del proyecto correspondiente y ejecutar:

```powershell
docker compose stop ingestion
docker compose run --rm --no-deps --entrypoint python ingestion /opt/six/servicio/recuperar.py '<sha256_rec>'
docker compose up -d --no-build ingestion
```

La operación conserva la copia y el primer registro de cuarentena y no borra el manifiesto. El bloqueo impide el cambio si hay otro escritor cooperante activo. El hash debe corresponder al rechazo registrado; revisar primero el motivo. Los archivos temporales de publicación y lotes interrumpidos no se barren automáticamente tras una caída abrupta.

## Validación D04.2

Desde PowerShell en `docker-edition`, construir únicamente la imagen ingestion y utilizar un nombre de proyecto nuevo:

```powershell
docker compose build ingestion
.\validar_d04.ps1 -R01 '<ruta_R01>' -R02 '<ruta_R02>' -Proyecto 'six-d042-prueba1' -OmitirCompilacion
```

El guion rechaza el volumen `<proyecto>_datos` si ya existe y lo conserva tras la prueba. No elimina `six-d04-validacion_datos`. Ajusta la espera de error a dos segundos y el máximo a tres para la prueba aislada. En la ejecución D04.2 se comunicaron los tres marcadores, dos eventos únicos y un REC inválido en cuarentena; no se repitió la prueba en la revisión documental. Para comprobar limpieza y permisos reales, revisar el directorio `ingesta/temporales_rec` y los logs en el proyecto elegido. La lectura Spark de D04 previa se comunicó desde `local[2]`, no acredita el clúster distribuido para esta nueva versión.