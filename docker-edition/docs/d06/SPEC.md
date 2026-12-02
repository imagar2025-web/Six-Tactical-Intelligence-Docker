# D06 — Silver batch en Scala

El objetivo de D06 consiste en reproducir en Docker Edition las transformaciones y el contrato Silver de `src/silver.py`, `notebooks/02_silver.ipynb` y `notebooks/06_validacion_silver.ipynb`, sin modificar el proyecto Databricks. La implementación consume la instantánea completa de `bronze/replays_raw` fijada mediante una versión Delta explícita y escribe siete destinos bajo `/opt/six/data/silver/`.

La clave física de las rondas es `sha256_rec`; las entidades derivadas de arrays añaden su posición. Las partidas se agrupan por `matchID` válido y las incidencias se identifican por `sha256_rec` y `regla`. Se conservan las colisiones lógicas, los valores desconocidos, las aptitudes y las incidencias; la igualdad de marcadores no permite inferir un empate. Los resultados y límites de la validación se registran en [VALIDATION.md](VALIDATION.md).
