package co.empresa.catalogo;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;

@RestController
@RequestMapping("/java")
public class ConsultasController {
  @GetMapping("/salud")
  public ResponseEntity<String> salud() {return ResponseEntity.ok("{\"estado\":\"ok\",\"servicio\":\"spring-boot\"}");}
  @GetMapping(value="/catalogo/productos",produces="application/json")
  public ResponseEntity<String> productos() throws Exception {
    String base = System.getenv().getOrDefault("CATALOGO_HTTP_URL","http://127.0.0.1:8001");
    String token = System.getenv().getOrDefault("CATALOGO_API_KEY","");
    if(token.isBlank())return ResponseEntity.status(503).body("{\"error\":\"Configura CATALOGO_API_KEY\"}");
    HttpClient client=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build();
    HttpRequest peticion=HttpRequest.newBuilder(URI.create(base+"/api/catalogo/productos?limite=15"))
      .timeout(Duration.ofSeconds(12)).header("X-API-Key",token).GET().build();
    HttpResponse<String> respuesta=client.send(peticion,HttpResponse.BodyHandlers.ofString());
    return ResponseEntity.status(respuesta.statusCode()).header(HttpHeaders.CONTENT_TYPE,MediaType.APPLICATION_JSON_VALUE).body(respuesta.body());
  }
}
