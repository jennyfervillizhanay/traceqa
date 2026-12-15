<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/branding/traceqa-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="frontend/public/branding/traceqa-light.svg">
    <img src="frontend/public/branding/traceqa-light.svg" width="210" alt="TraceQA">
  </picture>
</p>

# TraceQA

**Gestión de calidad de software, trazabilidad y control de entregas**

[![CI](https://github.com/jennyfervillizhanay/traceqa/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/jennyfervillizhanay/traceqa/actions)
![Version](https://img.shields.io/badge/version-0.1.0-3979C7)
![Angular](https://img.shields.io/badge/Angular-22-DD0031)
![Backend](https://img.shields.io/badge/FastAPI-Python-009688)
![Database](https://img.shields.io/badge/PostgreSQL-17-336791)


Plataforma local de aseguramiento de calidad del software para relacionar requisitos, casos de prueba, ejecuciones, defectos y releases. Permite consultar la cobertura, registrar evidencia y evaluar si una entrega cumple sus criterios de salida.

La aplicación incorpora un conjunto de datos ficticios identificado en la interfaz. Ningún resultado de demostración representa una validación de sistemas externos.

![Dashboard claro](docs/screenshots/dashboard-1440-light.png)

[Consultar la galería de capturas](docs/screenshots/README.md)

## Resultados de validación técnica

| Comprobación | Resultado |
|---|---|
| Backend SQLite | 66 pruebas aprobadas |
| Backend PostgreSQL | 66 pruebas aprobadas |
| Frontend Angular / Vitest | 26 pruebas aprobadas |
| Playwright E2E | 45 pruebas aprobadas |
| Comprobaciones adicionales | 2 aprobadas |
| Combinaciones de rutas, tamaños y temas | 136 |
| Relaciones de trazabilidad verificadas | 691 |
| Informes PDF y Excel | 16 + 1 exportación filtrada |
| Compilación, lint y typecheck | Correctos |
| Auditorías de dependencias | Sin vulnerabilidades conocidas detectadas |

Las 66 pruebas de backend se ejecutan sobre dos motores
de base de datos. No representan 132 casos diferentes.

Validación local cerrada el 15 de diciembre de 2026.

[Informe técnico de revisión](docs/verification/prepublication/RESULTADOS.md).

## Stack y organización

- Angular 22 y TypeScript estricto. Componentes standalone, rutas lazy, formularios reactivos y estado con signals.
- FastAPI, Pydantic, SQLAlchemy y Alembic.
- PostgreSQL 17 y Docker Compose.
- ReportLab para PDF, OpenPyXL para Excel.
- Lucide SVG, Inter e IBM Plex Mono servidos localmente.
- Pytest, Angular/Vitest, Playwright, axe-core, ESLint, Prettier, Ruff y auditorías de dependencias.

```text
TraceQA/
  backend/app/              Modelos, API, identidad, métricas, importación e informes
  backend/alembic/         Migraciones reproducibles
  backend/tests/           Pruebas unitarias, API e integración
  frontend/src/app/core/   Servicios, tipos y configuración de módulos
  frontend/src/app/shared/ Componentes reutilizables
  frontend/src/app/features/ Vistas con carga diferida
  frontend/tests/          Flujos E2E y revisión visual/accesibilidad
  frontend/public/        Marca, fuentes e iconos locales
  docs/architecture/      Auditoría, decisiones, modelo y fórmulas
  docs/verification/      Resultados y artefactos de comprobación
  scripts/                Inicialización y herramientas locales
```

El prototipo original se conserva en `frontend/index.html`, `frontend/styles.css` y `docs/references`. La aplicación Angular usa los archivos de `frontend/src`; los archivos del prototipo no forman parte del bundle ejecutable.

## Arranque local

Requisitos: Docker con Compose. Node 24.15 o posterior de la rama 24 para desarrollar el frontend. Python 3.14 para ejecutar las herramientas Python sin contenedor.

Desde esta carpeta:

```sh
python3 scripts/init.py
docker compose up --build -d
```

La primera orden genera contraseñas aleatorias en `.env` y guarda el acceso en `.local-credentials`, ambos con permisos de propietario y excluidos de Git. No sobrescribe una configuración existente. No uses `.env.example` sin completar sus valores.

- Aplicación: http://localhost:5194
- API y salud: http://localhost:8094/api/health
- Documentación de API: http://localhost:8094/api/docs
- OpenAPI: http://localhost:8094/api/openapi.json
- Cuenta inicial: `admin@example.com`. Consulta la contraseña en el archivo privado `.local-credentials`.

Al arrancar, la API espera a PostgreSQL, ejecuta las migraciones y carga el conjunto ficticio si no hay usuarios. Los cambios se conservan en el volumen exclusivo `traceqa_traceqa-data`.

```sh
docker compose ps
docker compose logs --tail=80 api
docker compose stop
docker compose start
```

No uses `down -v` si quieres conservar tus datos. Los otros proyectos PMO no son necesarios para ejecutar TraceQA.

## Funcionalidades

- Visión general con indicadores calculados sobre datos persistidos, matriz filtrable, detalle de requisito, distribución de resultados, Quality Gates, defectos prioritarios y actividad.
- Creación, consulta, edición y archivo de proyectos, requisitos, casos, suites, ciclos, ejecuciones, defectos, releases y actividades de cronograma.
- Búsqueda, ordenación, paginación y filtros por contexto. Proyecto seleccionado persistente entre módulos y recargas.
- Casos manuales o automatizados, requisitos vinculados, precondiciones, pasos y resultado esperado.
- Resultados con entorno, duración, responsable y evidencia textual o referencias.
- Severidad y prioridad independientes. Transiciones de estado validadas en servidor.
- Trazabilidad tabular y gráfica. Detección de requisitos sin cobertura, pruebas huérfanas y relaciones incompletas.
- Cinco criterios de salida configurables por proyecto o release. La API bloquea la aprobación si incumple alguno o falta evidencia.
- Cronograma de actividades con fechas, dependencias y progreso.
- Importación transaccional de JUnit XML y JSON. No se simulan conexiones externas.
- Auditoría con usuario, fecha, entidad, acción, resultado y campos modificados; solo lectura desde la API.
- Avisos internos por usuario, con lectura independiente y preferencia de recepción.
- Perfil, preferencias regionales, apariencia clara/oscura/sistema, cambio de contraseña y revocación de otras sesiones.
- Administración: creación de usuarios con rol y asignación de proyectos. Analista: edición en proyectos asignados. Consulta: lectura e informes.
- Ocho tipos de informe, con descarga PDF o Excel y filtros de detalle.

Consulta las definiciones exactas en [modelo y métricas](docs/architecture/002-modelo-y-metricas.md). La imagen de referencia contiene cifras de distintas poblaciones; la implementación prioriza la coherencia matemática entre pantalla y documentos.

## Desarrollo frontend

```sh
cd frontend
npm ci
npm start
```

`npm start` sirve Angular en 127.0.0.1:5194 y reenvía `/api` al backend 8094. Detén antes el servicio web de Compose para liberar ese puerto, manteniendo API y base de datos en marcha:

```sh
docker compose stop web
```

Para volver a la versión compilada, detén Angular y ejecuta `docker compose start web`.

## Pruebas

Backend en PostgreSQL aislado, sin publicar puertos ni tocar el volumen de desarrollo:

```sh
docker compose -f compose.checks.yml run --build --rm checks
docker compose -f compose.checks.yml down
```

Backend en SQLite en memoria:

```sh
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/ruff check app tests
.venv/bin/ruff format --check app tests alembic
```

Frontend:

```sh
cd frontend
npm ci
npm run lint
npm run format:check
npm run typecheck
npm test
npm run build
npm audit --omit=dev
```

E2E y accesibilidad, desde la raíz de TraceQA:

```sh
docker compose build
docker compose -f compose.test.yml up -d --wait
cd frontend
npx playwright install chromium
npm run test:e2e
cd ..
docker compose -f compose.test.yml down
```

Este entorno usa 5195/8095 y una base efímera. Las pruebas crean y modifican exclusivamente sus propios datos de demostración. Al repetir el conjunto completo, recrea el entorno E2E para partir del estado inicial. Las capturas se escriben en `docs/screenshots` y las descargas comprobadas en `docs/verification`.

Auditoría Python:

```sh
backend/.venv/bin/pip-audit -r backend/requirements.txt
```

Los resultados iniciales y sus límites se documentan en `docs/verification/RESULTADOS.md`. El refinamiento de marca y acceso se documenta en [la revisión del 11/12/2026](docs/verification/refinement/RESULTADOS.md). Un workflow preparado no implica que se haya ejecutado en GitHub.

## Informes e integraciones

[Consultar los 16 informes de ejemplo](examples/reports/README.md)

Selecciona proyecto y release, abre Informes y descarga el tipo deseado. Los PDF contienen marca, fecha, contexto, indicadores, gráfico, tablas con cabecera repetida y numeración. Excel incluye hojas diferenciadas, filtros, paneles inmovilizados, formatos, gráfico y fórmula de conciliación. Los textos de usuario que puedan interpretarse como fórmulas se neutralizan.

El centro de importaciones valida el lote completo y conserva un registro de importación aceptada o rechazada. Consulta [API e importaciones](docs/API.md) para el contrato y el ejemplo de GitHub Actions. No hay un proveedor de CI conectado ni se solicitan tokens de GitHub.

## Seguridad y límites de verificación

Consulta [SECURITY.md](SECURITY.md). La aplicación está configurada para localhost. La puesta en producción requiere HTTPS, endurecimiento y pruebas adicionales; no hay despliegue preparado ni autorizado fuera del equipo local.

La marca se reconstruye con geometrías SVG y tipografía Inter convertida en contornos. La fuente canónica está en `frontend/public/branding`, con versiones clara, oscura y monocromáticas, isotipos, favicon y PNG transparentes de 3200 px. No se incrustan capturas ni fuentes externas en los SVG.

La evidencia de pruebas automatizadas no equivale a una certificación WCAG, auditoría de seguridad externa o validación en todas las aplicaciones de Office. Las limitaciones funcionales y de verificación quedan registradas con los resultados.

El código fuente se distribuye mediante GitHub. La aplicación está diseñada para ejecución local.

La revisión opcional de archivos exportados puede reproducirse con `backend/.venv/bin/pip install -r backend/requirements-review.txt` y `backend/.venv/bin/python scripts/review_exports.py`. Genera el mosaico de páginas y la comprobación estructural de Excel en `docs/verification`; no sustituye la apertura y el recálculo nativos en Office.

El acceso se implementa en `frontend/src/app/features/auth`, con una tarjeta centrada y estilos encapsulados. Usa `traceqa-signin.svg`, una variante vectorial sin subtítulo. La ilustración y el selector de apariencia del antiguo acceso se han retirado; los temas se conservan dentro de Configuración. La revisión actual está en [simplificación y autenticación](docs/verification/login-simplification/RESULTADOS.md). La marca vectorial real se centraliza en `frontend/public/branding`. Para regenerarla: instala `backend/requirements-branding.txt`, ejecuta `scripts/build_branding.py`, después `node scripts/rasterize-brand.mjs` y finalmente `scripts/verify_branding.py`. Los PNG transparentes de informes se sincronizan automáticamente.

Las pruebas desactivan trazas, vídeo y snapshots automáticos de formularios, y anteponen un reporter de redacción de secretos a la consola y al informe HTML. No se deben adjuntar archivos privados de configuración a incidencias ni informes.

La revisión previa a publicación del 15/12/2026 se documenta en [el informe verificable](docs/verification/prepublication/RESULTADOS.md). No implica una publicación autorizada. Las capturas definitivas se generan en un entorno aislado con TRACEQA_CAPTURE_SCREENSHOTS=1.

Si los puertos de prueba predeterminados están ocupados, conserva los otros servicios y usa `TRACEQA_TEST_API_PORT=18095 TRACEQA_TEST_WEB_PORT=15195 docker compose -f compose.test.yml up -d --wait`, y desde frontend `TRACEQA_E2E_URL=http://localhost:15195 npm run test:e2e`. La base de pruebas es efímera e independiente del volumen local.
