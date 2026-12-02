# Validación D09 — 2 de diciembre de 2026

## Construcción y acceso

Se construyeron exclusivamente `six-tactical-api:d09` y `six-tactical-web:d09`; la construcción de Vue con `npm ci` y `vite build` terminó correctamente. Se accedió por HTTP a `http://127.0.0.1:18080/processing` con respuesta 200 y a la API mediante el proxy. `/api/health` devolvió API y PostgreSQL disponibles. La revisión visual en navegador queda pendiente de D10.

El usuario `six_api` mostró `SELECT = true` e `INSERT = false` sobre `operacion.replays`. `git check-ignore docker-edition/.env` confirmó que las credenciales locales están excluidas de Git. `git diff --check` terminó sin errores; Git notificó la conversión de finales de línea en archivos existentes.

## Carga y seguimiento

Una petición HTTP multipart entregó tres archivos: `d09_r04.rec` fue recibido con SHA-256 `4b7832c5d423eb22d9843f2bdd1e35df64dafc9f2e25f01eeb4181fa6e92f73c`; la copia de un replay existente devolvió `duplicate`; `invalid.txt` devolvió error de extensión. Otra petición rechazó `empty.rec` por estar vacío y `../escape.rec` por nombre inválido. Una comprobación directa de la función con límite de dos bytes rechazó un archivo sintético de tres bytes.

La ingesta acreditó la extracción y Bronze creó la versión 4. La API mostró la ejecución `fb168daefa4c4c70a3526501e6441b5e` en BRONZE, SILVER y GOLD. Mientras el procesamiento estaba en curso `/api/overview` conservó los indicadores publicados anteriores: 2 partidas, 3 rondas, 1 mapa, 2 equipos y 4 composiciones válidas. La ejecución terminó PUBLICADO. Un sondeo HTTP periódico observó el cambio a 2 partidas, 4 rondas, 1 mapa, 2 equipos y 6 composiciones válidas. El frontend solicita los mismos endpoints cada 15 segundos; no se verificó visualmente el cambio en un navegador.

Se reservó el resto de los REC para D10. No se repitieron las pruebas completas de D08, no se realizaron capturas ni se modificó Power BI. El alcance no incluye prueba de carga, prueba visual de todas las páginas o fallo abrupto de los servicios.
