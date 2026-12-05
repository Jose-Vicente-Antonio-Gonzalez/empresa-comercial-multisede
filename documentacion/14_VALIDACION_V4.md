# Comprobaciones de V4

**Proyecto base:** React + Vite, FastAPI Pasarela y 6 servicios, Neon externo.

- Suite Pasarela: 26 pruebas aprobadas (incluyen detalle permitido, sede denegada, preflight inactivo y proteccion remota).
- Catálogo 10, Identidad 6, Compras 8, Inventarios 4, Ventas 9, Reportes 4: **67 pruebas backend en total**.
- Pruebas frontend Node puro sobre mapeo de permisos y filtros: **11 aprobadas**.
- `py ejecutar.py --pruebas`: ejecuta las siete suites Python y las pruebas Node.
- Inspector de Git: `git add .` + `py publicacion/revisar_repositorio.py` comprobado, sin env ni SQL privados preparados.
- `python -m compileall` comprobó los archivos Python.

**Pendiente**: aquí no hay acceso al registro `registry.npmjs.org` (error DNS EAI_AGAIN): no se pudo completar `npm install` ni `npm run build`, ni ejecutar React en navegador. Comprueba la compilacion en Windows con Node ya instalado ANTES de subir el repo.

**Pendiente**: pruebas end-to-end contra las seis bases Neon del usuario y la vista publicada en Render. No se han ejecutado operaciones reales ni borrado registros. El procedimiento de apertura de sede sigue siendo de planificacion, no de aprovisionamiento de nuevas particiones.
