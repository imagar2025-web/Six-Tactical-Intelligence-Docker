# Validación del paquete — 2 de diciembre de 2026

## Estructura PBIP y PBIR

82 archivos JSON/PBIP/PBIR/PBISM con declaración de esquema validados con `jsonschema` contra los esquemas oficiales de Microsoft y sus referencias. Resultado: **0 errores**.

Tema validado contra el esquema oficial Microsoft `reportThemeSchema-2.160.json`. Propiedades de los visuales y de las páginas contrastadas adicionalmente con ese catálogo. Los párrafos de los cuadros de texto usan la representación de arrays de PBIR, distinta de la representación de sobrescritura del esquema del tema; se verificaron sus valores y estructura por separado.

Comprobados: cinco páginas, 71 objetos dentro del lienzo, referencias visuales a columnas y medidas existentes, cinco particiones DirectQuery, servidor/base solicitados, medidas con nombres únicos y rutas relativas entre informe y modelo.

## Modelo TMDL

Deserialización real con `Microsoft.AnalysisServices.Tabular.TmdlSerializer.DeserializeDatabaseFromFolder`, biblioteca TOM **19.113.3.0**, instalada con SQL Server Management Studio. Resultado: cinco tablas, 41 columnas, 29 medidas y cero relaciones. Las cinco particiones se reconocen como DirectQuery.

Esta lectura comprueba formato y metadatos TMDL. No ejecuta M, SQL ni DAX y no sustituye la apertura en Desktop.

## Fuentes

Consultas y esquema leídos del commit completo `77a7ebd96d1cc446feaf387ec2830a1d3932019c`. `servicio.py` confirma que `consulta_01.sql` a `05.sql` crean las vistas `bi.dashboard_01` a `05`. Se incluyen copias y hashes de origen en `reference/` y `provenance.json`.

## Actualización automática

Las cinco páginas contienen `pageRefresh` con `show=true`, `refreshType=APR`, `duration=00:00:10`. Las propiedades y el valor APR están contemplados por los esquemas oficiales. La interpretación efectiva del intervalo y el funcionamiento de la actualización requieren comprobación local en Power BI Desktop.

## Pendiente en el equipo del usuario

- Apertura y renderizado real en Power BI Desktop, incluida la apariencia y el comportamiento de cada visual.
- Autenticación PostgreSQL y comprobación del esquema actualmente publicado en localhost.
- Ejecución y plegado de las consultas SQL; ejecución de las medidas DAX y contraste de resultados.
- Filtros, actualización por página y guardado como PBIX.

No se consultó la base de datos, no se cargaron registros y no se generó un PBIX. No se modificó el pipeline ni el repositorio remoto.

## Salida de las comprobaciones realizadas

```text
JSON files validated against official schemas: 82
Theme checked against official Microsoft 2.160 schema
Visual field references, canvas bounds, page count, DirectQuery partitions: checked
Errors: 0

TMDL deserialized by Microsoft TOM. Tables: 5. Measures: 29. Relationships: 0.
Overview: DirectQuery, 5 columns
Map Coverage: DirectQuery, 7 columns
Compositions: DirectQuery, 10 columns
Operators: DirectQuery, 12 columns
Teams: DirectQuery, 7 columns
TOM library version: 19.113.3.0
```
