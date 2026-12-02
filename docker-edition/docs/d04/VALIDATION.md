# D04 — Validación

## Cierre D04.2 — evidencia comunicada

La integración real D04.2 se comunicó satisfactoria. Los datos siguientes fueron facilitados como resultados de ejecución; no se repitieron en esta revisión:

```text
Imagen reconstruida: 2.8 segundos; etapa Go reutilizada
VALIDACION_D04_CORRECTA inicial
VALIDACION_D04_CORRECTA reinicio
VALIDACION_D04_CORRECTA recuperado
Eventos válidos y únicos: 2
REC inválido: 3 intentos antes del rechazo
ingesta/temporales_rec: vacío
Cuarentena: REC 12 bytes; metadatos 465 bytes; 185:185; permisos 600
Spark master: local[2]
Ambos eventos: integridad SHA-256 true; estado PROCESADO; contrato 1
Time taken: 2.094 seconds, Fetched 2 row(s)
```

Se comunicó procesamiento de archivos válidos durante los errores y lectura del volumen `six-d042-prueba1_datos`. La recuperación manual produjo el extracto literal:

```text
Reintento autorizado: 0789b5d98dda3f707ab91e312c488bbe83a26e0e8478bf3f09513b00b9cafbf5
```

El estado posterior comunicado fue `clasificacion=DESCONOCIDO`, `estado=ESPERA`, `intentos=2` y `ruta_rec=invalido.rec`. El servicio se detuvo antes del tercer intento; no se acredita el agotamiento de ese nuevo ciclo. La lectura observada fue local y no demuestra distribución en el clúster Spark. Las evidencias de la ejecución anterior quedan identificadas históricamente más abajo.


## Historial — comprobaciones previas

En Windows con Python 3.13.5, las pruebas del contrato usaron una sustitución de importación `fcntl` para poder importar el módulo; no probaron el bloqueo Linux. Salida real:

```text
Ran 4 tests in 0.039s

OK
```

Se verificaron publicación repetida, conservación de bytes UTF-8 y hash, rechazo de conflicto y de crudo alterado y recuperación de evento ausente. `python3.13.exe -m compileall -q docker-edition/ingestion docker-edition/tests` terminó sin salida de error. `docker compose -f docker-edition/compose.yaml config --quiet` terminó con código 0 y advertencias de acceso a la configuración Docker. `docker info` y WSL fallaron por acceso denegado. No se construyó la imagen ni se ejecutó el parser real.

## Histórico — pendientes anteriores

La ejecución Linux y el guion `validar_d04.ps1` deben comprobar el servicio real, lock, UID/GID, permisos, parser, publicación tras arranque, duplicado, temporal, error, reinicio y recuperación. El guion crea un proyecto y volumen de prueba separados, exige que el volumen de prueba no exista y lo conserva. No acredita atomicidad conjunta ni garantiza durabilidad después de pérdida de energía. La integración preparada no se ha ejecutado. Los resultados esperados y comandos se detallan en [documentación técnica](TECNICA.md).

Comprobación de sintaxis PowerShell efectuada mediante `System.Management.Automation.Language.Parser`: ambos scripts se analizaron sin errores. La verificación de lectura de Spark sobre eventos creados por ingesta sigue pendiente.

## D04.1 — Comprobaciones

En Windows con Python 3.13.5 se ejecutaron cinco pruebas unitarias, incluida la incompatibilidad de hash del parser:

```text
Ran 5 tests in 0.043s

OK
```

`compileall` y `docker compose config --quiet` finalizaron correctamente; Compose mostró advertencias de acceso a la configuración Docker. `docker info` continuó devolviendo acceso denegado. No se ha construido ninguna de las dos imágenes ni comprobado el acceso remoto al commit, la descarga de módulos, la integridad del ejecutable compilado o la integración real. La etiqueta oficial de Go figura en Docker Hub, pero no se ha descargado aquí.
## D04.1 — Compilación comunicada y corrección de la validación

La ejecución independiente comunicó los siguientes datos. El bloque transcribe los valores facilitados; no reproduce un registro completo de terminal:

```text
Build: 16/16 FINISHED
Imagen: six-tactical-ingestion:3.12.10
Go: go1.27.4
Commit: dec19fa786a4591b63cb44e12891a51461915557
SHA-256: ea66f5712886f55bc0ba8431644527f04fca391b1f7f274cb1ea865822b5d0e8
Hash del ejecutable: coincidente con los metadatos
R01 y R02: disponibles
```

La integración se interrumpió en la comprobación inicial porque `docker volume inspect` informó que el volumen no existía y PowerShell detuvo el script con `ErrorActionPreference = 'Stop'`. Se sustituyó por `docker volume ls --format '{{.Name}}'`, con comprobación del código de salida y coincidencia exacta mediante `-contains`. Un volumen existente sigue bloqueando la prueba; un fallo al listar volúmenes también la detiene. No se repitió la integración ni se reconstruyó la imagen en esta revisión; quedan pendientes los resultados de ejecución del servicio y la prueba integral.

## Histórico D04.2 — resultados anteriores al cierre

La ejecución independiente comunicó compilación con Go `go1.27.4`, commit `dec19fa786a4591b63cb44e12891a51461915557` y SHA-256 `ea66f5712886f55bc0ba8431644527f04fca391b1f7f274cb1ea865822b5d0e8`. Se comunicaron cuatro REC descubiertos, tres contenidos únicos, una copia, dos extracciones, un REC inválido y cero conflictos. Se facilitaron los marcadores literales `VALIDACION_D04_CORRECTA inicial` y `VALIDACION_D04_CORRECTA reinicio`.

La recuperación observada se registró literalmente así; se comunicó que en el ciclo hubo cero extracciones nuevas y dos REC procesados anteriormente:

```text
2026-12-01 12:26:15,806 INFO Evento publicado: beef844ab81ea4b3e0de0301c99e7b0625a6c0fb4d65e929e6c9f9db47d3398e.json
```

La ejecución comunicó el siguiente bloqueo Linux:

```text
BlockingIOError: [Errno 11] Resource temporarily unavailable
RuntimeError: Ya existe un escritor de ingesta
```

Lectura Spark comunicada; los valores corresponden a eventos y hashes únicos:

```text
Spark master: local[2]
2       2
Time taken: 2.674 seconds, Fetched 1 row(s)
```

No se facilitó el marcador final de recuperación. El servicio de validación se comunicó detenido y su volumen conservado.

Se observó durante la publicación:

```text
rm: cannot remove '/tmp/4ac4e1413ce446fe98185eb1e6d94534.carga': Operation not permitted
```

La propiedad diferente del archivo copiado por `docker cp` y la política de `/tmp` son una hipótesis compatible; no se inspeccionaron UID ni permisos del archivo concreto. La nueva publicación utiliza stdin y un temporal creado por el servicio dentro del volumen, que se elimina en `finally`. Una interrupción abrupta puede dejar temporales; no se acredita limpieza tras pérdida de proceso o energía.

Las pruebas locales de D04.2 ejecutadas con Python 3.13.5 incluyeron simulaciones del parser y errores deliberados. Extracto real:

```text
Ran 9 tests in 0.162s

OK
```

No se ejecutó la nueva integración Docker ni se verificaron Linux, permisos del volumen, cuarentena real o limpieza tras una interrupción. D04.2 permanece pendiente de validación de ejecución. Las pruebas unitarias de política no acreditan el parser real.
