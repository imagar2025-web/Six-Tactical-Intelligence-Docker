#!/bin/sh
# Se ejecuta dentro del contenedor master con los JAR suministrados por Spark.
set -eu
if [ "${SIX_COORDINADO:-0}" != "1" ]; then
  mkdir -p /opt/six/data/coordinador
  exec 9>/opt/six/data/coordinador/.lock
  flock -n 9 || { echo "Coordinador activo; ejecución manual rechazada" >&2; exit 1; }
fi
if [ "$#" -ne 1 ]; then
  echo "Uso: ejecutar.sh <version_bronze>" >&2
  exit 1
fi
directorio=$(mktemp -d /tmp/six-silver-d06-XXXXXX)
mkdir "$directorio/clases"
java -cp '/opt/spark/jars/*' scala.tools.nsc.Main -classpath '/opt/spark/jars/*' -d "$directorio/clases" /opt/six/scripts/silver/*.scala
jar cf "$directorio/silver.jar" -C "$directorio/clases" .
exec /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=${SIX_DRIVER_HOST:-master} --class Silver "$directorio/silver.jar" "$1"
