# Six Tactical Intelligence — Power BI Docker Edition

Proyecto editable PBIP + PBIR + TMDL, preparado a partir del commit `77a7ebd96d1cc446feaf387ec2830a1d3932019c` de `imagar2025-web/Six_Tactical_Intelligence_DP-750`.

## Abrir y guardar como PBIX

1. Si usas el ZIP, extrae **toda la carpeta** a una ubicación local. Conserva juntas las carpetas `SixTactical.Report` y `SixTactical.SemanticModel` y el archivo `SixTactical.pbip`.
2. Abre `SixTactical.pbip` con una versión actual de **Power BI Desktop para Windows** compatible con proyectos PBIP, informes PBIR y modelos TMDL. Si tu versión expone estas funciones en **Archivo → Opciones y configuración → Opciones → Características de versión preliminar**, actívalas y reinicia Desktop. Los nombres pueden variar con el idioma y la versión.
3. Alternativa de apertura: `SixTactical.Report/definition.pbir`. Su referencia relativa abre también el modelo editable.
4. El entorno Docker existente debe estar operativo y haber publicado las cinco vistas. Este paquete no inicia ni cambia contenedores. La conexión del modelo ya está escrita: **servidor `localhost:15432`**, **base `six_tactical`**.
5. Cuando Desktop solicite autenticación, elige autenticación de **base de datos** e introduce las credenciales locales reales de tu entorno. No están incluidas en este proyecto. Consulta tu configuración local existente sin compartirla. Si Desktop no pregunta, abre **Configuración de origen de datos → Editar permisos** para esta conexión.
6. Si Desktop pide autorizar las consultas SQL nativas, revisa las consultas `sql/consume_dashboard_01.sql` a `05.sql`: son consultas de lectura sobre las vistas `bi`. No ejecutes archivos de referencia como si fueran una migración.
7. Comprueba que cada tabla indica **DirectQuery**, que cargan las cinco páginas y que los filtros y visuales funcionan. Si solicita aplicar cambios de consulta, revísalos y aplícalos para inicializar el modelo.
8. En cada página, selecciona el fondo y revisa **Formato de página → Actualización de página**: activada, intervalo fijo de **10 segundos**. La definición PBIR incluye `pageRefresh` con `show=true`, `refreshType=APR` y `duration=00:00:10`. Su funcionamiento queda pendiente de comprobar en tu versión de Desktop.
9. Usa **Archivo → Guardar como** y selecciona **Power BI (.pbix)**. Guarda con un nombre nuevo, por ejemplo `SixTactical_Docker.pbix`. Conserva también esta carpeta como fuente editable. El PBIX se genera localmente en Desktop; no se incluye un PBIX simulado.

## Contenido

| Página, en inglés | Vistas utilizadas | Contenido |
|---|---|---|
| Executive Overview | 01, 02, 05 | Cinco indicadores principales, cobertura de calidad y resultados de equipos |
| Operator Performance | 04 | Filtros de operador/lado, pick rate, win rate y detalle |
| Team Compositions | 03 | Filtros de mapa/zona/lado y tabla de alineaciones |
| Maps & Sites | 02, 03 | Calidad por mapa y observaciones de composiciones por zona |
| Team Performance | 05 | Filtros de equipo/lado, victorias/derrotas, tasas y detalle |

Tema: lienzo `#101319`, paneles `#1C212B`, acento `#E5B636`. Incluye tarjetas, gráficos de barras, tablas y desplegables. Los textos del informe y los nombres visibles del modelo están en inglés; los valores de la base se conservan tal cual.

Hay cinco tablas, 41 columnas y 29 medidas DAX; 71 objetos en las páginas, incluidos títulos y notas. No contiene datos de ejemplo, cachés ni credenciales.

## Criterios de modelado

- Las cinco tablas **no tienen relaciones**: las vistas representan granularidades distintas. Los filtros actúan sobre la vista de su visual. En Maps & Sites hay un filtro de mapa para calidad y otro para composiciones.
- Las consultas originales `consulta_01.sql` a `consulta_05.sql` son las que el coordinador utiliza para crear las vistas en ese commit. El informe consume las vistas existentes; no vuelve a crear objetos PostgreSQL.
- `dashboard_03.operadores` y `nombres_operadores` se convierten de JSONB a texto en el SELECT, conforme a la documentación D08. Se conserva el array y su orden; no se inventan operadores ni se expanden filas.
- `dashboard_03` no contiene identidad de equipo. La página Team Compositions muestra composiciones por lado/mapa/zona, sin atribuirlas a un equipo.
- Los indicadores de Overview usan MAX sobre la única fila agregada de la vista. Los recuentos de las otras vistas usan SUM en medidas explícitas.
- Win rate se recalcula como `SUM(victorias) / (SUM(victorias) + SUM(derrotas))`. Los resultados desconocidos quedan fuera del denominador; un denominador cero devuelve blanco.
- Pick rate solo se devuelve para un operador seleccionado o representado por barra/fila. Usa selecciones divididas por oportunidades, tomando MAX de oportunidades por lado y sumando entre lados. El denominador está repetido por operador en el mart: no se suma entre operadores. Un total con varios operadores queda en blanco.
- Los porcentajes originales permanecen ocultos para evitar promedios accidentales. Las columnas numéricas tienen resumen predeterminado desactivado; los visuales usan las medidas explícitas.
- Observaciones de composiciones, observaciones de jugadores y observaciones de equipos no equivalen a partidos o rondas físicas. Las notas del informe identifican estas diferencias.
- Actualizar una página vuelve a consultar el último serving publicado; no inicia el pipeline ni garantiza nueva información cada 10 segundos. Consultas distintas pueden atravesar dos publicaciones PostgreSQL, como advierte D08.

## Qué está comprobado y qué falta

Consulta `documentation/VALIDACION.md` para los resultados efectivos. Se han comprobado la estructura JSON contra los esquemas públicos oficiales, las referencias de campos, los límites del lienzo y la lectura del modelo con Microsoft TOM.

**No se ha abierto ni validado en Power BI Desktop. No se ha consultado PostgreSQL ni ejecutado el DAX en un motor.** La autenticación, el plegado SQL efectivo, el aspecto final, los valores y la actualización automática requieren la comprobación local descrita arriba.

Si una visualización falla, conserva el proyecto y anota su página, título y mensaje exacto. No cambies el pipeline para corregir un problema de visualización. Para contraste manual, `sql/check_views_readonly.sql` contiene únicamente consultas de lectura.

## Archivos de apoyo

- `documentation/field-mapping.json`: columna inglesa → vista/campo real y tipo del modelo.
- `documentation/measures.json`: medidas y fórmulas.
- `documentation/provenance.json`: commit y hashes de archivos fuente.
- `reference/docker-edition/`: copias del esquema, documentación D08, consultas y código de publicación que sustentan el modelo. Son evidencia; no se ejecutan al abrir el proyecto.
- `SixTacticalTheme.json`: copia del tema para importarlo manualmente si lo necesitas.

El proyecto se ha creado en una carpeta independiente. No se ha clonado, editado ni publicado ningún cambio en el repositorio y no se ha modificado el pipeline.

## Referencias

- [Fuentes del commit solicitado](https://github.com/imagar2025-web/Six_Tactical_Intelligence_DP-750/tree/77a7ebd96d1cc446feaf387ec2830a1d3932019c/docker-edition).
- [Formato del informe y apertura de PBIR](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report).
- [Modelo semántico y TMDL](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset).
- [Conector PostgreSQL y consultas nativas](https://learn.microsoft.com/en-us/power-query/connectors/postgresql).
- [Actualización automática de página](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-automatic-page-refresh).

