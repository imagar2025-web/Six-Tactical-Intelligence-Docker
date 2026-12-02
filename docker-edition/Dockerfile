FROM apache/spark:4.1.0-scala2.13-java17-python3-ubuntu
USER root
RUN test -f /opt/spark/jars/scala-library-2.13.17.jar \
 && python3 -c "import sys; assert sys.version_info[:3] == (3, 10, 12)" \
 && mkdir -p /home/spark/.ivy2 /opt/six/data/landing/rec /opt/six/data/landing/json /opt/six/data/bronze /opt/six/data/silver /opt/six/data/gold /opt/six/data/checkpoints /opt/six/data/quarantine /opt/six/data/validacion \
 && chown -R spark:spark /home/spark /opt/six
ENV HOME=/home/spark PYSPARK_PYTHON=python3 PYSPARK_DRIVER_PYTHON=python3
USER spark
WORKDIR /home/spark
