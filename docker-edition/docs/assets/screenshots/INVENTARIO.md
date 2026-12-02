# Inventario de capturas reales recuperadas

Revisión: 2 de diciembre de 2026. **Paquete parcial: cinco PNG de Vue D09.** No se han generado, recortado, recomprimido, anotado ni redimensionado imágenes. Se conservan los nombres descriptivos que ya esperaba el README.

## Acceso y procedencia

- Fuente material: `Capturas_D09_D10.zip`, disponible en el espacio de trabajo del usuario. Su nombre no implica que contenga capturas Power BI o de la demostración D10: solo incluye las cinco imágenes indicadas abajo.
- El manifiesto de origen declara los nombres originales de subida. Se conservan en `manifest-sha256.json`; no se ha podido contrastar directamente con los adjuntos iniciales del chat. Los cinco hashes sí se han comprobado contra los archivos del ZIP accesible.
- La lectura del chat de referencia `6b0fb9e7-4f40-83eb-b64d-33434f0ceb70` devolvió cinco turnos recientes, sin cursor adicional y sin adjuntos accesibles. Por ello no permite recuperar las otras imágenes mencionadas por el usuario.
- La búsqueda de imágenes en el espacio de trabajo y sus ZIP no encontró las capturas D10 solicitadas. Aparecen dos PNG de un paquete D05.1, fuera del alcance D09/D10; no se incluyen ni se presentan como evidencia de Spark concurrente D10.
- Las cinco imágenes incluidas se han inspeccionado visualmente. Son capturas de pantalla de 1680 × 1050 píxeles. La integridad se documenta mediante SHA-256.

## Correspondencia documental

En la tabla, los destinos son recomendaciones de inserción; todavía no se han modificado los documentos del repositorio.

| Archivo | Contenido visible y pie sugerido | README.md | DEMOSTRACION.md | PRUEBA_REPRODUCIBLE.md |
|---|---|---|---|---|
| `d09-01-overview.png` | Vue D09: Overview con 2 partidas, 4 rondas, 1 mapa, 2 equipos y 6 composiciones válidas; tres ejecuciones Published. | Uso de la aplicación / Capturas | Aplicación y Power BI: referencia visual de Vue anterior a D10 | Pipeline y serving: estado histórico previo; no resultado final D10 |
| `d09-02-import.png` | Vue D09: Import Replays con selector y zona de arrastre vacíos. | Uso de la aplicación / Capturas | Ejecución: identificar la pantalla de carga | Recepción y duplicados: aspecto de la pantalla; no acredita recepción ni detección de duplicados |
| `d09-03-processing.png` | Vue D09: cuatro replays con extracción y etapas completadas/publicadas; tres ejecuciones Published y versión Bronze más reciente 4. | Uso de la aplicación / Capturas | Ejecución: identificar las columnas de seguimiento | Pipeline y serving: estados publicados visibles; no acredita procesamiento en curso D10 |
| `d09-04-status.png` | Vue D09: API Available, PostgreSQL available y última ejecución Published. | Uso de la aplicación / Capturas | Aplicación y Power BI: System Status | Disponibilidad: estado mostrado; no prueba actividad de todos los contenedores |
| `d09-05-analytics.png` | Vue D09: Analytics con instrucciones de conexión y las cinco categorías del informe independiente. | Uso de la aplicación / Capturas | Aplicación y Power BI: acceso a la guía de BI | Power BI y cierre: referencia de navegación; no es una captura del informe Power BI |

Desde `README.md`, el enlace a cada imagen debe empezar por `docker-edition/docs/assets/screenshots/`. Desde `docker-edition/docs/DEMOSTRACION.md` y `PRUEBA_REPRODUCIBLE.md`, debe empezar por `assets/screenshots/`.

Ejemplos:

```markdown
<!-- README.md -->
![Vue D09: Overview con indicadores históricos](docker-edition/docs/assets/screenshots/d09-01-overview.png)

<!-- DEMOSTRACION.md o PRUEBA_REPRODUCIBLE.md -->
![Vue D09: etapas publicadas del pipeline](assets/screenshots/d09-03-processing.png)
```

## Imágenes que faltan

| Evidencia solicitada | Estado |
|---|---|
| Power BI D10 — Overview | Original no accesible |
| Power BI D10 — Coverage | Original no accesible |
| Power BI D10 — Compositions | Original no accesible |
| Power BI D10 — Operators | Original no accesible |
| Power BI D10 — Teams | Original no accesible |
| Recepción D10 con resultado de carga | Original no accesible; Import Replays vacío no la sustituye |
| Procesamiento D10 en curso | Original no accesible; Processing D09 publicado no lo sustituye |
| Spark concurrente D10 | Original no accesible |
| Vue final D10 | Original no accesible; Overview D09 muestra cifras anteriores |
| BI final D10 | Original no accesible; podría coincidir con una de las cinco páginas, pero no puede comprobarse |

Estas categorías no fijan un número de archivos únicos: una imagen podría servir para más de una. No se crean archivos vacíos ni enlaces a imágenes ausentes. Para completar el paquete se necesitan esos adjuntos originales.

## Contradicción de D10 comprobada

El README público consultado el 2 de diciembre de 2026 contiene «D10 sigue pendiente de demostración integral con Power BI», pero después incluye «Demostración integral comunicada». El protocolo ya recoge resultados históricos y sus límites. Fuentes consultadas:

- [README público](https://github.com/imagar2025-web/Six-Tactical-Intelligence-Docker/blob/main/README.md).
- [Guía de demostración](https://github.com/imagar2025-web/Six-Tactical-Intelligence-Docker/blob/main/docker-edition/docs/DEMOSTRACION.md).
- [Protocolo de prueba](https://github.com/imagar2025-web/Six-Tactical-Intelligence-Docker/blob/main/docker-edition/docs/PRUEBA_REPRODUCIBLE.md).

Redacción propuesta para sustituir la frase obsoleta:

> D10 cuenta con una demostración integral comunicada por el usuario, con los resultados y límites recogidos en PRUEBA_REPRODUCIBLE.md. Se incorporan cinco capturas históricas de Vue D09; las capturas Power BI y del recorrido D10 no están disponibles en este paquete. No se confirmó expresamente la ausencia de refresco manual ni la detección de duplicados desde el navegador en D10. La instalación limpia no se ha validado integralmente en otro equipo.

También debe actualizarse la tabla de capturas del README para marcar estas cinco como incorporadas y eliminar la afirmación de que toda la evidencia visual se incorporará en D10. La guía de demostración describe pasos para repetir la prueba; las capturas históricas deben etiquetarse como tales. No convertir observaciones comunicadas en validación independiente ni declarar completadas comprobaciones pendientes.
