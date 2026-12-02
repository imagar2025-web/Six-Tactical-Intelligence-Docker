#!/bin/sh
# Compilación con los JAR ya incluidos en la imagen Spark de D06.
set -eu
if [ "${SIX_COORDINADO:-0}" != "1" ]; then
  mkdir -p /opt/six/data/coordinador
  exec 9>/opt/six/data/coordinador/.lock
  flock -n 9 || { echo "Coordinador activo; ejecución manual rechazada" >&2; exit 1; }
fi
if [ "$#" -ne 7 ]; then
  echo "Uso: ejecutar.sh <partidas> <rondas> <equipos> <jugadores> <incidencias> <metadatos> <eventos>" >&2
  exit 1
fi
directorio=$(mktemp -d /tmp/six-gold-d07-XXXXXX)
mkdir "$directorio/clases"
java -cp '/opt/spark/jars/*' scala.tools.nsc.Main -classpath '/opt/spark/jars/*' -d "$directorio/clases" /opt/six/scripts/gold/Gold.scala
jar cf "$directorio/gold.jar" -C "$directorio/clases" .
exec /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=${SIX_DRIVER_HOST:-master} --class Gold "$directorio/gold.jar" "$@"
