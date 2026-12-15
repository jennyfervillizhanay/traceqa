# Auditoría inicial y decisiones de arquitectura

Fecha de revisión: 11/12/2026.

El directorio inicial contenía `index.html` y `styles.css`, un prototipo estático con navegación por anclas, indicadores fijos y el logotipo verde anterior. La carpeta `TraceQA` estaba vacía. No había configuración de Git, dependencias, backend ni persistencia. El editor mencionaba `style.css`, pero ese archivo no estaba presente en el inventario inicial.

El prototipo se conserva sin alterar su contenido en `frontend/index.html`, `frontend/styles.css` y en `docs/references`. La aplicación Angular utiliza `frontend/src/index.html` y `frontend/src/styles.css`. No se reutiliza el logotipo antiguo. Las imágenes aprobadas y el encargo están conservados junto al prototipo.

La aplicación se implementa en la carpeta existente `TraceQA`. No se registra ningún Site ni se configura un remoto Git. El alcance es local.

## Componentes y servicios

Angular 22, TypeScript estricto, componentes standalone y rutas con importación dinámica por funcionalidad. Los formularios reactivos se generan a partir de metadatos de cada recurso. El estado de cuenta, proyecto, release e indicadores reside en servicios tipados con signals. Los formularios se validan de nuevo en el backend.

Se utilizan los SVG oficiales de Lucide como recursos locales. El adaptador `lucide-angular` disponible declaraba compatibilidad hasta Angular 21, de modo que no se forzó su instalación sobre Angular 22. Inter e IBM Plex Mono se sirven localmente e incluyen sus licencias.

FastAPI y Pydantic validan la entrada. SQLAlchemy gestiona las consultas y transacciones. PostgreSQL 17 es la base de desarrollo. Alembic mantiene una primera migración cuyo esquema está congelado en `migration_0001.py` y no depende de la evolución futura de los modelos.

Los módulos comparten operaciones de listado, búsqueda, ordenación, paginación, edición, consulta y archivo. Se mantienen modelos separados para entidades y relaciones. No se eliminan registros desde la interfaz.

## Entornos

- Desarrollo: proyecto Compose `traceqa`, frontend 5194, API 8094 y volumen `traceqa_traceqa-data`.
- E2E: proyecto `traceqa-test`, frontend 5195, API 8095 y PostgreSQL efímero en tmpfs.
- Integración backend: proyecto `traceqa-checks`, PostgreSQL efímero `traceqa_unit_test`, sin puertos publicados.
- Pruebas unitarias backend: SQLite en memoria con claves foráneas activas y transacciones reales.

No se comparten redes, volúmenes o puertos con ProjectOps, Delivery Intelligence o FlowRisk. PostgreSQL no publica un puerto en el host.

## Identidad de marca

El refinamiento corporativo sustituye los contenedores raster anteriores por SVG de geometrías y contornos tipográficos reales. El símbolo se reconstruye con rectángulos redondeados, trazados, curvas y vaciados; los caracteres Inter 800/400 se convierten en paths. Las variantes no contienen `<image>`, Base64, texto dependiente de fuentes ni fondos blancos. El directorio canónico es `frontend/public/branding`. `backend/assets/branding` es una copia de empaquetado generada para informes. Los PNG transparentes proceden exclusivamente de estos vectores.

## Datos de demostración

La inicialización es reproducible e idempotente: si ya existe un usuario, no se vuelve a cargar el conjunto. Se generan dos proyectos ficticios, con Portal de Clientes como referencia. Las evidencias sintéticas indican que no provienen de ejecuciones contra un sistema externo. Crear un proyecto desde la aplicación produce un proyecto sin la marca de demostración.
