# Piloto opcional Spring Boot — Catálogo

**No se inicia con `py ejecutar.py`.** Java Spring Boot no sustituye las seis API Python. Este módulo muestra interoperabilidad entre tecnologías: expone un pequeño endpoint Java que consulta la API HTTP de Catálogo.

Para ejecutarlo necesitas **Java 21 + Maven** y que el servicio FastAPI Catálogo esté activo localmente en puerto 8001.

```powershell
cd extensiones\spring-boot-catalogo
$env:CATALOGO_HTTP_URL="http://127.0.0.1:8001"
$env:CATALOGO_API_KEY="valor_de_CLAVE_CATALOGO_del_env"
mvn spring-boot:run
```

El piloto expone `http://localhost:8020/java/salud` y `http://localhost:8020/java/catalogo/productos`. Lee `pom.xml` y `src/main/java` para estudiar el controlador que consume el HTTP de Catálogo. Usa claves solo en variables de entorno, no dentro de clases Java.

No fue compilado con Maven en el entorno de creación; se entrega como ejemplo de integración **pendiente de probar**. Mantener Spring Boot opcional reduce duplicación y coste de mantenimiento del núcleo.
