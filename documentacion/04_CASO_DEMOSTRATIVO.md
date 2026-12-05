# 04 — Recorrido guiado de funcionamiento

El botón **Recorrido guiado** dentro del portal muestra diez escenas. El estado de avance se conserva en el navegador local. **No ejecuta escrituras automáticas**: se abre el módulo correspondiente y cada usuario decide qué acción realizar.

| Nº | Actor | Situación | Módulo y resultado esperado |
|---:|---|---|---|
| 1 | Gerencia | Conocer estado general | Reportes → vista corporativa (datos agregados por sede) |
| 2 | Inventarios | Falta producto o stock insuficiente | Inventarios → alertas de reabastecimiento |
| 3 | Compras | Solicitar mercancía | Compras → nueva orden y sus detalles |
| 4 | Compras | Recibir parcialmente | Compras → recepción asociada a orden; prueba de agregación |
| 5 | Inventarios | Registrar existencias | Inventarios → actualización del almacén y producto |
| 6 | Vendedor | Cliente solicita productos | Ventas → pedido de sede autorizada |
| 7 | Vendedor | Cliente paga parte | Ventas → pago y denegación de acceso a otra sede |
| 8 | Auditor | Comprobar operaciones | Identidad → auditoría y restricción de edición de Catálogo |
| 9 | Administrador | Incorporación de empleado | Usuarios → crear cuenta con rol y sede |
| 10 | Administrador | Falla de un servicio | Simulación visual de indisponibilidad de Compras |

### Cómo usarlo en una exposición

1. Abre `http://127.0.0.1:8010` e inicia sesión con `gerencia`.
2. Entra a **Recorrido guiado**. Comienza en la primera escena y abre Reportes.
3. Cierra sesión, ingresa con el perfil que indica la siguiente escena y vuelve a Recorrido. Conserva la posición.
4. Para acciones de escritura usa IDs de prueba existentes de tu BD Neon; lee el resultado y revisa el dato en su módulo. Si registras una orden real, anota su identificador antes de continuar a Recepción.
5. Al probar vendedor Norte, verifica que sus pedidos sean de la sede 1. Un intento de la sede 2 debe devolver **403** en la Pasarela.
6. Para el incidente, utiliza el botón **Simular caída de Compras**. **No deshabilita una base Neon ni provoca un fallo real**, por seguridad y reproducibilidad.

### Preguntas que responde el recorrido

- ¿Por qué seis bases y no una sola? Responsabilidad de cada dominio, posibilidad de desacoplamiento y consultas consolidadas de lectura.
- ¿Quién puede registrar? Lo determina `permisos.py` y se valida en la Pasarela, no en el botón de la interfaz.
- ¿Por qué el vendedor ve solo una sede? Pertenece a ella en Identidad y Ventas usa vistas limitadas.
- ¿Qué significa una agregación? Una recepción solo puede contener detalles solicitados en una orden; una devolución solo puede contener un producto vendido en el pedido relacionado.
- ¿Qué pasa si un módulo no responde? Las llamadas fallan de forma controlada y la Pasarela devuelve una indisponibilidad del servicio afectado.

### Limitaciones pendientes de ampliar

No se implementó una simulación real de red, un motor de workflow orquestado ni la reversión automática de toda la cadena compra→inventario→venta. El recorrido actual es **interactivo e instructivo**, con acciones auténticas del sistema iniciadas voluntariamente.
