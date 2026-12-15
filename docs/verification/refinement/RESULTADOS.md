# Refinamiento visual y técnico de TraceQA

> El diseño de acceso de este informe es histórico. La pantalla actual y sus pruebas se documentan en [simplificación y autenticación](../login-simplification/RESULTADOS.md), revisión del 12/12/2026.

Fecha: 11/12/2026 · Europe/Madrid. Trabajo exclusivo sobre la aplicación local existente. Sin publicación en GitHub ni despliegue externo.

## Resultado

Se reconstruye la identidad en SVG real, se sustituye el acceso por una composición corporativa responsive y se reutiliza la marca transparente en el encabezado, favicon, Swagger, PDF y Excel. Los módulos de gestión, permisos, métricas, importación y datos existentes se conservan.

El acceso presenta el título «Control de calidad y trazabilidad», campos inicialmente vacíos, iconografía discreta, mostrar/ocultar contraseña, validación con foco en el primer error, mensajes genéricos, estado de carga y bloqueo de envíos duplicados. El panel derecho representa Requisitos → Pruebas → Evidencias → Validación → Entrega mediante SVG isométrico. No incorpora motores 3D ni imágenes genéricas. Se mantienen los tres modos de apariencia, las fuentes locales Inter e IBM Plex Mono y los tokens compartidos.

## Archivos modificados y añadidos

| Grupo | Archivos principales | Propósito |
| --- | --- | --- |
| Marca canónica | `frontend/public/branding/*` | Ocho SVG vectoriales, PNG con transparencia, manifiesto y guía de uso |
| Marca de informes | `backend/assets/branding/*`, `backend/assets/swagger/favicon.png` | Copias generadas para empaquetado y documentación API |
| Acceso modular | `frontend/src/app/features/auth/login.ts`, `login.html`, `login.css`, `workflow-illustration.ts`, `workflow-illustration.svg` | Componente de acceso y composición gráfica con estilos encapsulados |
| Integración frontend | `frontend/src/app/app.ts`, `frontend/src/app/app.html`, `frontend/src/app/core/api.ts`, `frontend/src/styles.css`, `frontend/src/index.html` | Integración del componente, carga del contexto antes de mostrar la sesión, marca y favicon |
| Informes | `backend/app/reports.py`, `backend/tests/test_branding.py` | Logo transparente en PDF/Excel conservando métricas y fórmulas |
| Pruebas | `frontend/src/app/features/auth/login.spec.ts`, `frontend/tests/auth-refinement.spec.ts`, `frontend/tests/redact-secrets.ts`, `frontend/tests/navigation.spec.ts`, `frontend/playwright.config.ts`, `frontend/package.json` | Verificación de acceso, responsive, apariencia y protección de artefactos |
| Herramientas | `scripts/build_branding.py`, `rasterize-brand.mjs`, `verify_branding.py`, `assets.py`, `rotate_local_password.py`, `audit_private_artifacts.py`, `backend/requirements-branding.txt` | Regeneración reproducible y comprobaciones locales |
| Seguridad y documentación | `.gitignore`, `README.md`, `docs/architecture/*`, este informe | Exclusiones privadas, decisiones y evidencia |
| Referencia histórica | `docs/references/brand-original.png` | Original raster conservado como referencia; fuera de los recursos activos |

Se retiran los antiguos wrappers SVG rasterizados y sus copias de marca activas. La carpeta canónica es `frontend/public/branding`; la copia del backend se genera desde ella.

## Comprobaciones de marca e informes

- Ocho SVG analizados: sin `<image>`, `feImage`, Base64, texto dependiente de fuentes externas, scripts ni imágenes raster incrustadas. Tipografía convertida en contornos.
- Logos horizontales de unos 15 KB. Versiones clara, oscura y monocromáticas, isotipos independientes y favicon.
- PNG horizontales RGBA de 3200 px con alfa entre 0 y 255. Isotipos de 1024 px y favicon de 64 px.
- PDF de ejemplo: nueve páginas, marca incorporada, sin páginas vacías ni bloques fuera de límites. Primera página renderizada e inspeccionada visualmente.
- Excel de ejemplo: logo RGBA de 3200 px incorporado, planificación de 240 pruebas, conciliación cero y fórmula `=C9-C10-C13` conservada. Comprobación estructural con OpenPyXL; no implica revisión o recálculo nativo en Office.

Evidencias: [marca](branding.json), [informes](reports-branding.json), [PDF](branding-report.pdf), [Excel](branding-report.xlsx) y [primera página renderizada](branding-pdf-first-page.png).

## Revisión visual y accesibilidad

Capturas reales de Chromium en escritorio 1920 × 1080, portátil 1366 × 900, tableta 768 × 1024 y móvil 390 × 844, tanto en claro como en oscuro. Se inspeccionaron personalmente las composiciones, jerarquía, márgenes, marca y ausencia de desbordamiento. En tableta y móvil, la ilustración continúa debajo del formulario.

Capturas de acceso (evidencia conservada localmente) · Escritorio claro (evidencia conservada localmente) · Escritorio oscuro (evidencia conservada localmente) · Móvil claro (evidencia conservada localmente).

Las pruebas comprueban axe-core WCAG A/AA en las ocho combinaciones, navegación por teclado, orden de foco, etiquetas, errores, ausencia de correo precargado y de rutas privadas en pantalla, carga sin envíos duplicados, apariencia Sistema al cambiar el dispositivo y `prefers-reduced-motion`. La validación no equivale a certificación WCAG ni sustituye una revisión con lector de pantalla o navegadores nativos Safari/Firefox.

## Seguridad

El acceso conserva los endpoints, cookies HttpOnly/SameSite, CSRF, Argon2id, límites de intentos, permisos y validaciones existentes. Los errores visibles no reproducen detalles arbitrarios del servidor. Se elimina de la interfaz la indicación del archivo privado y no se precarga el correo del administrador.

La rotación local actualiza el hash, revoca las sesiones y guarda los valores únicamente en `.env` y `.local-credentials`, con permisos 600 y exclusión de Git. La comprobación exige rechazo de la contraseña anterior y aceptación de la nueva, sin incluirlas en logs o argumentos. Los archivos temporales privados también están ignorados.

Durante la revisión se detectó que un informe de fallo podía incluir el valor del campo de contraseña. Se desactivaron trazas, vídeo y snapshots automáticos y se añadió redacción previa a los reporters de consola y HTML, incluidos errores, pasos y adjuntos. La redacción se comprobó en memoria. Al terminar las pruebas se ha rotado nuevamente la contraseña y se han auditado 260 artefactos con ambos valores, sin mostrarlos: cero coincidencias. La contraseña anterior devuelve 401 y la nueva 200; la sesión de comprobación se cierra. Véanse rotación (evidencia conservada localmente) e [higiene de artefactos](private-artifacts.json).

## Resultados de pruebas

La primera ejecución completa de esta revisión terminó con 35 casos aprobados y cinco esperas agotadas en navegación. La repetición conserva todas las aserciones: espera de aserción de 90 segundos, presupuesto general de cinco minutos y diez minutos para cada recorrido de 17 rutas. Estos límites se aplican al runner, no cambian el comportamiento de la aplicación ni constituyen una medición de rendimiento.

| Comprobación | Resultado confirmado |
| --- | --- |
| Backend SQLite | 56 pruebas aprobadas |
| Backend PostgreSQL aislado | 56 pruebas aprobadas |
| Angular/Vitest | 15 pruebas aprobadas |
| Marca SVG/PNG | 8 variantes aprobadas |
| Regresión Playwright | 40 escenarios aprobados: 35 en ejecución completa y cinco en repetición dirigida |
| Navegación y accesibilidad general | 17 rutas × 4 anchos × 2 temas = 136 combinaciones aprobadas entre ambas ejecuciones |
| ESLint, Prettier, TypeScript, Ruff | Aprobados |
| Compilación Angular de producción | Aprobada |

La repetición de los cinco casos terminó sin fallos. Ninguna aserción se elimina o se sustituye por una comprobación más débil. Registros: [ejecución completa](playwright-initial.txt) y [repetición dirigida](playwright-retry.txt).

La base local conserva 132 requisitos y 264 casos de prueba entre sus proyectos; no se ha reinicializado.

El backend emite un aviso de deprecación de Starlette/httpx, sin fallos. Las bases y redes de pruebas son independientes de los servicios locales y de los demás proyectos PMO. La aplicación se conserva en http://localhost:5194.

## Estado de entrega local

Aplicación y API comprobadas con HTTP 200 después de actualizar el entorno privado. Los SVG servidos coinciden byte a byte con la fuente canónica. Los servicios aislados de pruebas y comprobaciones están detenidos; se conserva el volumen local y la aplicación en marcha. Comprobación de servicios y marca servida (evidencia conservada localmente).
