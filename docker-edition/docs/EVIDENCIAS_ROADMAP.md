# Evidencias, alcance pendiente y posibles evoluciones

## Resultados documentados

Las validaciones especializadas contienen método, versiones, comandos, recuentos y limitaciones. D05.1 observó R01/R02 en Bronze y recuperación probada del checkpoint; las pruebas integrales D05 conservan escenarios pendientes. D06 contrastó siete tablas Silver con la referencia PySpark sobre dos replays. D07 comparó 16 objetos Gold con las consultas de referencia, sin diferencias observadas en la muestra y con reejecución de contenido. D08 acreditó publicación de los 16 objetos, cinco vistas, rollback transaccional, estados y recuperación ordenada. D09 acreditó compilación, respuestas HTTP, validación de cargas y publicación de un REC nuevo.

Resultados finales D09 observados: 2 partidas, 4 rondas, 1 mapa, 2 equipos y 6 composiciones válidas. El hash del replay incorporado y el identificador de ejecución constan en [D09 VALIDATION](d09/VALIDATION.md). Esos valores describen la instantánea de validación y no son objetivos permanentes del sistema.

## Evidencia visual

El usuario informó que las cinco páginas web fueron inspeccionadas visualmente. Las capturas definitivas se incorporarán bajo `docker-edition/docs/assets/screenshots/` al recibir los archivos:

| ID | Pantalla | Nombre | Estado |
|---|---|---|---|
| D09-01 | Overview | `d09-01-overview.png` | Archivo por incorporar |
| D09-02 | Import Replays | `d09-02-import.png` | Archivo por incorporar |
| D09-03 | Processing | `d09-03-processing.png` | Archivo por incorporar |
| D09-04 | System Status | `d09-04-status.png` | Archivo por incorporar |
| D09-05 | Analytics | `d09-05-analytics.png` | Archivo por incorporar |

No se incrustan imágenes ausentes ni se declara la inspección reportada como captura verificable. D10 queda reservado para las evidencias del informe Power BI, la conexión DirectQuery y la demostración integral. La conexión y las visualizaciones del proyecto Power BI siguen pendientes de validación en Desktop, como se indica en su [LEEME](../Six_Tactical_Intelligence_PowerBI/LEEME.md).

La documentación D11 preparada constituye un borrador profesional de la entrega técnica; D10 y D11 no se declaran fases cerradas. La memoria final, la presentación pública y la publicación del repositorio quedan fuera de este alcance.

## Roadmap propuesto

Las siguientes ideas son posibilidades futuras, no funcionalidades implementadas ni compromisos de planificación:

- **Kafka y arquitectura dirigida por eventos:** desacoplar productores y consumidores cuando el volumen o la variedad de fuentes justifiquen infraestructura adicional.
- **Machine Learning competitivo:** estudiar modelos de rendimiento únicamente con datos suficientes, objetivos definidos y validación de sesgos.
- **Recomendaciones de composiciones:** generar sugerencias explicables respetando mapas, lados, reglas del juego y límites de la evidencia.
- **Despliegue público:** preparar operación, copias, observabilidad, secretos y seguridad antes de exponer servicios.
- **Autenticación y usuarios:** añadir identidad, autorización por rol y auditoría si el producto deja de ser exclusivamente local.
- **Escalabilidad y optimización:** medir primero los cuellos de botella para dimensionar cómputo, almacenamiento e índices a partir de evidencia.

Cada evolución requeriría una fase aprobada, criterios de validación y revisión de costes y riesgos.
