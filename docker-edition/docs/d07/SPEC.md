# D07 — Gold batch en Scala

El objetivo de D07 consiste en reproducir las 16 consultas de [03_gold.ipynb](../../../R6-Tactical-Intelligence/notebooks/03_gold.ipynb) mediante Spark SQL ejecutado desde Scala, a partir de versiones explícitas de una ejecución Silver completa. Se generan seis dimensiones, cuatro tablas de hechos y seis data marts bajo `/opt/six/data/gold/`. Las consultas de [09_consultas_dashboard.ipynb](../../../R6-Tactical-Intelligence/notebooks/09_consultas_dashboard.ipynb) permanecen como referencia para D09, sin modificar el proyecto Databricks.

La cobertura, los denominadores y la exclusión de resultados desconocidos preservan las reglas Silver. D07 no automatiza nuevas llegadas ni implementa el dashboard. Los resultados acreditados y las limitaciones constan en [VALIDATION.md](VALIDATION.md).
