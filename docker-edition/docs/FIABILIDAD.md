# Calidad, seguridad y fiabilidad

## Procedencia e idempotencia

La ingesta registra el hash SHA-256 del replay y del JSON resultante, rutas y procedencia del parser. La API calcula de nuevo el hash durante la recepción y delega en `cargar_rec.py`, que vuelve a comprobarlo antes de publicar con enlace atómico sin reemplazar archivos. El coordinador usa el manifiesto y las claves de replay para distinguir contenido ya recibido. Bronze aplica las claves del contrato y conserva la procedencia.

Los MERGE de Silver acreditan entidades por sus claves de dominio y permiten repetir una instantánea sin cambiar el contenido esperado. Gold materializa los resultados derivados de versiones explícitas. Las validaciones D06/D07 observaron reejecuciones sin diferencias sobre R01/R02; la equivalencia cubre esa muestra, no todos los casos posibles.

## Calidad y aptitud analítica

Silver conserva incidencias identificadas como DQ e INC y separa tres aptitudes. Un replay puede ser utilizable para resultados sin ser válido para composiciones o mapa/zona. Gold propaga desconocidos como nulos y excluye las observaciones que no cumplen los requisitos del análisis correspondiente. No se deduce empate por igualdad de marcador ni se convierte un desconocido en cero. Las reglas y los códigos originales se describen en la documentación Silver y su validador; D05 mantiene escenarios integrales pendientes.

## Exclusión y transacciones

Bronze mantiene un escritor y checkpoint. El coordinador usa `flock` en el volumen y advisory lock PostgreSQL para evitar coordinadores simultáneos; los lanzadores batch manuales respetan el mismo bloqueo. El procesamiento analítico se serializa.

PostgreSQL publica las 16 tablas Gold, cinco vistas y estado PUBLICADO en una transacción. Si una sentencia falla, el rollback preserva el último serving confirmado. D08 probó un error tardío durante actualización y observó que las cinco vistas y el estado anterior permanecieron válidos. Cada consulta ve datos confirmados; una operación BI que requiera un snapshot común entre múltiples consultas debe mantener una transacción con aislamiento apropiado.

## Acceso y límites de seguridad

El usuario `six_api` recibe permisos SELECT sobre `operacion.replays`, `operacion.ejecuciones` y `bi.dashboard_01`; no tiene permiso de inserción. La escritura de archivos API se limita al volumen compartido y reutiliza la rutina de publicación. FastAPI no recibe socket Docker. Los puertos expuestos se enlazan a loopback y las contraseñas permanecen en `.env`, excluido de Git.

La SPA no incluye autenticación de usuarios. El enlace a loopback limita el acceso a la máquina local, no sustituye autenticación si se instala un proxy o se amplía la exposición. El volumen local y PostgreSQL precisan copias de seguridad, permisos del host y protección de credenciales. No existe alta disponibilidad ni recuperación ante pérdida física de esos volúmenes.

## Garantías observadas y escenarios pendientes

**Comprobado:** hashes y duplicados en cargas D09; rechazo de extensiones, traversal y archivos vacíos; límite de tamaño mediante prueba directa; rol API de solo lectura; publicación transaccional y rollback D08; reinicio ordenado de coordinador; actualización de indicadores después de completar un nuevo REC. D05–D07 recogen la muestra y pruebas de equivalencia/repetición.

**Pendiente o limitado:** no se probó caída abrupta durante una transacción, competencia entre un productor distinto de la API y una carga con el mismo contenido, prueba de carga, rotación automática de credenciales ni alta disponibilidad. La equivalencia de datos usa una muestra acotada. La prueba interactiva de Power BI Desktop y sus actualizaciones pertenece a D10. La inspección visual web fue comunicada por el usuario; la evidencia fotográfica se añadirá al entregable cuando esté disponible.
