# Informe inicial de implementación y verificación

> Informe histórico de la implementación inicial. La marca y el acceso descritos aquí han sido sustituidos por el [refinamiento visual y técnico](refinement/RESULTADOS.md), que incluye los resultados actuales de esas áreas.

Fecha: 11/12/2026. TraceQA 0.1.0. Entorno local en Europe/Madrid. Sin publicación ni conexión a un proveedor externo.

## Resultado funcional

Aplicación Angular y API FastAPI con PostgreSQL, migración `0001` y carga sintética reproducible. Servicios de desarrollo vinculados a localhost, base de datos sin puerto público y volumen propio. La carga inicial del Portal de Clientes contiene 120 requisitos y 240 casos de prueba. Los datos se conservan al reiniciar.

Se implementaron proyectos, requisitos, pruebas, suites, ciclos, ejecuciones, defectos, trazabilidad, Quality Gates, releases, cronograma, importación, auditoría, avisos internos, perfil, preferencias y exportaciones. Las operaciones de gestión incluyen consulta, creación, edición y archivo con confirmación; los recursos restringidos comprueban rol y proyecto en el servidor.

La aplicación usa el logotipo oficial, la paleta aprobada, fuentes locales y navegación superior. Se conservó el contenido del prototipo y se verificó su igualdad mediante SHA-256 entre `frontend/index.html` / `frontend/styles.css` y sus copias de referencia. Los archivos que se ejecutan son los de `frontend/src`.

## Comprobaciones ejecutadas

| Comprobación | Resultado |
| --- | --- |
| Backend con SQLite en memoria | 54 pruebas aprobadas |
| Backend con PostgreSQL aislado | 54 pruebas aprobadas |
| Componentes, servicios, formularios, fechas y temas Angular | 10 pruebas aprobadas |
| Playwright | 26 pruebas aprobadas |
| Navegación, axe-core y reflow | 17 rutas × 4 anchos × 2 temas = 136 combinaciones aprobadas |
| Dashboard | Capturas en 390, 768, 1440 y 1920 px, claro y oscuro |
| Apariencia Sistema | Cambio automático de preferencia del dispositivo y persistencia comprobados |
| Consola del navegador | Sin excepciones JavaScript no controladas en los escenarios E2E |
| Compilación Angular de producción | Aprobada |
| TypeScript estricto | Aprobado |
| ESLint, Prettier, Ruff y formato Python | Aprobados |
| Dependencias de producción npm y Python | Sin vulnerabilidades conocidas detectadas por las herramientas utilizadas |
| Salud de API, conexión PostgreSQL y migración | Aprobadas |
| PDF y Excel | Generación, descarga, estructura y conciliación comprobadas |
| Publicación GitHub / despliegue externo | No realizada |

Las pruebas de navegación recorren Inicio, Proyectos, Requisitos, Casos, Suites, Ciclos, Ejecuciones, Defectos, Trazabilidad, Quality Gates, Releases, Cronograma, Integraciones, Informes, Auditoría, Perfil y Configuración. El conjunto usa Chromium. Las ocho capturas del dashboard complementan las comprobaciones automatizadas; no se presenta la navegación automatizada como revisión visual manual de todas las pantallas.

Los flujos funcionales cubren inicio/cierre de sesión, requisito persistente tras recarga, caso relacionado, ejecución, defecto, búsqueda y paginación, bloqueo de aprobación, descargas, perfil y apariencia, importación, contexto de proyecto y archivo con Escape/confirmación.

El backend comprueba además expiración y revocación, CSRF, origen, límite de intentos, permisos de consulta, aislamiento de proyectos, integridad de enlaces, denominadores, último resultado, aprobación, revocación por cambio de calidad, transiciones de defectos, importaciones atómicas, rechazo de XML con entidades externas, límite de tamaño, ocho tipos de informe y neutralización de fórmulas.

## Archivos y decisiones

El inventario completo se guarda en `files.txt`. Los grupos principales son:

- `backend/app`: configuración, modelos, seguridad, recursos, cálculos, importación, informes y datos sintéticos.
- `backend/alembic`: esquema inicial congelado y migración reproducible.
- `backend/tests`: pruebas de API, negocio, seguridad y exportaciones.
- `frontend/src/app`: servicios, tipos, componentes compartidos y módulos con carga diferida.
- `frontend/public`: logotipo original, variantes PNG/SVG, fuentes e iconos con licencias.
- `compose*.yml`, Dockerfiles y Nginx: desarrollo y pruebas independientes.
- `.github/workflows/ci.yml`: pipeline preparado con comprobaciones obligatorias y fallo ante errores.
- `README.md`, `SECURITY.md`, `docs/API.md` y `docs/architecture`: instalación, límites y decisiones técnicas.

La arquitectura y las definiciones de indicadores se detallan en `docs/architecture`. El adaptador Angular de Lucide declaraba incompatibilidad con Angular 22; se utilizan sus SVG oficiales sin forzar dependencias. En esta fase inicial, los SVG de marca incorporaban el raster original. El refinamiento posterior los sustituye por geometrías y contornos vectoriales reales; consulta el informe enlazado al principio.

## Problemas detectados y corregidos

1. El prototipo no tenía persistencia ni comportamiento funcional y utilizaba la marca anterior. Se conserva como referencia y se migra a componentes y API.
2. El correo inicial con dominio reservado `.local` no superaba la validación. Se usa `admin@example.com` para la cuenta sintética, con contraseña aleatoria privada.
3. Los formularios dinámicos podían inicializar sus controles después de abrir el diálogo. Se sincroniza su renderizado antes de mostrarlo y se mantienen los controles estables.
4. Los selectores simples y múltiples requerían value accessors diferentes. Se implementaron ramas de formulario separadas y etiquetas explícitas.
5. El selector de contexto podía mostrar una opción distinta tras recargar. Se enlaza con los controles de Angular y se conserva el proyecto elegido.
6. La carga diferida del CSS de producción dependía de un manejador inline bloqueado por CSP. La compilación sirve el CSS directamente.
7. Se detectaron contrastes insuficientes en estados y hover del avatar. Se ajustaron los tonos semánticos de texto y los estados interactivos.
8. Una tabla desplazable no recibía foco por teclado en móvil. Las regiones de tabla son enfocables y están etiquetadas.
9. Se corrigieron la ruta del logotipo en PDF, el origen de la escala del gráfico, los anchos de tabla y la impresión del gráfico en Excel.
10. Una aprobación podía quedar obsoleta al registrar un resultado nuevo. Se reevalúa y revoca con auditoría si deja de cumplir los criterios.
11. Se evita que una respuesta anterior de listado sustituya un filtro más reciente.

## Seguridad verificada y alcance

Argon2id, cookies HttpOnly/SameSite, CSRF, expiración, revocación, rate limiting, RBAC, acceso por proyecto, validación de entrada, ORM, importación segura, límite de solicitudes, cabeceras, CSP, auditoría y exportación segura están implementados. Los contenedores web/API usan usuarios no privilegiados y las credenciales locales tienen permisos 600 y están excluidas de Git.

La documentación de API sirve Swagger UI 5.36.0 localmente, con inicialización autorizada mediante nonce CSP. El explorador es de consulta. No necesita cargar recursos desde un CDN durante su uso.

Los servicios y bases de pruebas son independientes del entorno de desarrollo y sus datos. Los informes de ejemplo son de demostración y contienen los registros creados durante los E2E; sus cifras pueden diferir de la carga inicial intacta de desarrollo.

## URLs y órdenes

- Aplicación: http://localhost:5194
- API: http://localhost:8094/api/health
- Documentación: http://localhost:8094/api/docs
- OpenAPI: http://localhost:8094/api/openapi.json

Arranque: `python3 scripts/init.py` y `docker compose up --build -d` desde TraceQA. Credenciales en `.local-credentials`, sin publicar la contraseña. Las órdenes completas de desarrollo y pruebas están en README.

## Limitaciones y revisión pendiente

- No se ha ejecutado el pipeline en GitHub ni conectado un proveedor CI/CD. La importación de archivos sí está operativa y probada.
- El objetivo WCAG 2.2 AA se verifica parcialmente con axe, semántica y teclado; quedan revisión manual con lector de pantalla y zoom nativo al 200 %, y pruebas nativas en Safari/Firefox.
- Los XLSX se han comprobado estructuralmente con OpenPyXL, incluyendo hojas, formatos, filtros, paneles, gráfico, fórmulas y conciliación independiente. No se ha ejecutado el recálculo ni la revisión visual en Microsoft Excel/LibreOffice nativos.
- Los PDF se han renderizado para revisión de páginas, logotipo, tablas y gráficos; se comprueba que no hay páginas vacías ni bloques fuera de los límites. Los resultados detallados están en `exports-review.json`.
- Las evidencias son texto y referencias. No hay un almacén de adjuntos, envío de correo, SSO, MFA ni recuperación de contraseña por correo.
- Administración permite crear usuarios con rol y proyectos asignados. No se implementa una pantalla de edición posterior o eliminación de cuentas ajenas.
- El cálculo de calidad carga el alcance seleccionado en memoria. No se han realizado pruebas de carga ni establecido métricas de rendimiento para grandes volúmenes.
- La auditoría es inmutable desde la aplicación, pero no frente a un administrador de PostgreSQL. No hay sellado criptográfico externo.
- La configuración local HTTP requiere adaptación y revisión antes de un futuro servicio público con HTTPS. No se ha realizado pentest externo ni una restauración en otro equipo.
- La suite backend emite un aviso de deprecación de Starlette sobre la compatibilidad con httpx. No produce fallos de pruebas; se mantiene como observación de mantenimiento.

Estas limitaciones no se presentan como funciones operativas ni como verificaciones completadas. No se afirma certificación, invulnerabilidad, integración externa activa o preparación para producción pública.
