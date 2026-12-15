# Revisión previa a publicación de TraceQA

Fecha de cierre: 15/12/2026, Europe/Madrid. Entorno local en http://localhost:5194. Sin commits, publicación en GitHub ni modificaciones de otros proyectos. Se mantienen el diseño, la paleta, el logotipo y la organización de las pantallas.

## Resultado y alcance

Se corrigen la persistencia de datos tras un 401, las respuestas tardías de sesiones anteriores, la restauración de apariencia, la superposición de paneles y varias condiciones de Quality Gates. Se aclaran las bases de los porcentajes, se verifican métricas y trazabilidad contra PostgreSQL y se enriquecen exclusivamente criterios de aceptación sintéticos. Los resultados persistidos no se modifican.

La revisión local no autoriza una exposición pública del servicio. Los límites de verificación y los requisitos de despliegue pendientes están al final de este informe.

## 1. Aviso de sesión y datos protegidos

El texto «Inicia sesión para continuar» procede de `backend/app/auth.py`, cuando la cookie no corresponde a una sesión válida o su caducidad ha vencido. El cliente anterior presentaba el error mediante `Api.message`, pero mantenía el usuario y el snapshot del dashboard. Tampoco existía una retirada programada de la vista al caducar la sesión. Esa combinación permitía visualizar información cargada anteriormente junto con el aviso.

No se puede determinar retrospectivamente qué petición concreta produjo el aviso observado sin el registro de red de aquella pestaña. Sí se identifica y corrige el defecto que permitía que el aviso conviviera con datos protegidos.

Correcciones:

- El interceptor común invalida el estado local al recibir un 401 o un error de sincronización CSRF. Retira usuario, proyectos, releases, contexto, métricas, mensajes y paneles.
- Cada sesión tiene una generación. Las respuestas pendientes de una generación anterior se rechazan y no pueden restaurar snapshots o identidades. Una respuesta 401 anterior tampoco invalida un acceso nuevo.
- La restauración publica el usuario después de cargar su contexto. Los errores anteriores no sobreviven a un nuevo acceso.
- Login y `/auth/me` comunican la caducidad real almacenada en el servidor. El cliente retira la vista al alcanzarla y revalida al recuperar foco, al mostrar la ventana y cada 30 segundos.
- El cierre se propaga entre pestañas mediante un evento sin tokens ni credenciales. Los paneles y sus datos se limpian al invalidar la sesión.
- Las respuestas de `/api/v1/` usan `Cache-Control: no-store`.
- El menú de cuenta y el panel de notificaciones son mutuamente excluyentes: el segundo ya no puede cubrir «Cerrar sesión».

Pruebas: invalidación por 401, revocación real mediante el endpoint de sesiones, cierre entre pestañas, caducidad informada por el servidor y llegada de una respuesta después del cierre. Se prueban también la retirada de cachés y el rechazo de respuestas de una sesión anterior.

## 2. Credenciales y autenticación

Se comprueban `.local-credentials`, `.env`, el entorno del contenedor API y PostgreSQL sin mostrar sus valores. El administrador está activo, el hash es Argon2id y verifica la contraseña privada. Los archivos y el contenedor coinciden. No se ha vuelto a rotar una contraseña que ya era válida.

Playwright contra la aplicación real comprueba: contraseña incorrecta → 401; contraseña correcta → 200; persistencia tras recargar y abrir otra pestaña; cierre de sesión; eliminación de cookie; `/auth/me` → 401 después de salir. Se mantienen cookies HttpOnly/SameSite Strict, CSRF, origen, límite de intentos y permisos existentes.

Evidencias: credenciales y entorno (evidencia conservada localmente), [acceso local](local-auth.txt), servicios y caché (evidencia conservada localmente).

## 3. Indicadores, porcentajes y trazabilidad

El script `scripts/review_persisted.py` contrasta el cálculo de la aplicación con lecturas independientes de PostgreSQL, incluyendo una consulta de última ejecución mediante `row_number`. Se revisan los alcances de proyecto y release de ambos proyectos: cuatro alcances, cada uno con sus requisitos y relaciones persistidas.

Resultado del Portal de Clientes / Release 2.4.0, con datos de demostración existentes:

| Indicador | Valor comprobado | Base |
| --- | --- | --- |
| Requisitos activos | 120 | Alcance de release |
| Requisitos cubiertos | 108 · 90 % | 108 / 120 |
| Casos planificados | 240 | Casos únicos en alcance |
| Casos finalizados | 216 · 90 % | 216 / 240 planificados |
| Aprobados | 198 · 91,7 % | 198 / 216 finalizados |
| Aprobados sobre planificación | 82,5 % | 198 / 240 planificados |
| Aprobación de Quality Gates | 91,7 % | 198 / (198 aprobados + 18 fallidos) |
| Pendientes | 24 | Último estado por caso |
| Defectos abiertos | 18 | Activos, no cerrados |
| Defectos críticos abiertos | 2 | Severidad Crítica |

Se explicitan los denominadores en las tarjetas, la distribución y los informes. Bloqueada y Omitida cuentan como finalizadas, pero no aportan veredicto; En ejecución no cuenta como finalizada. El caso semillado no contiene esos tres estados adicionales, por lo que las tasas sobre finalizadas y sobre veredictos coinciden en este ejemplo. Las pruebas incluyen distribuciones con los seis estados para verificar la diferencia.

El gráfico conserva la organización actual, calcula «Otros estados» con claves estables y dispone de una descripción accesible que enumera los seis estados. El rótulo central se acorta a «Planificadas» para evitar que quede apretado en portátil.

Se contrastan los IDs de casos, últimas ejecuciones y defectos de cada fila de la matriz. Se verifican 691 relaciones de proyecto/release y enlaces entre requisitos, casos, ejecuciones, defectos, ciclos y actividades. La API sigue rechazando relaciones de otro proyecto o de una release incompatible.

Los paneles contextuales de registros y requisitos no sustituyen una selección reciente por un detalle o historial que llegue tarde. Los catálogos de relaciones también comprueban su versión de carga y el proyecto.

Evidencias: antes (evidencia conservada localmente), después del enriquecimiento (evidencia conservada localmente), comprobación posterior (evidencia conservada localmente), [preservación](preservation.json).

## 4. Requisitos sintéticos y conservación de datos

Se actualizan criterios de aceptación de 132 requisitos de proyectos marcados como demo. Se incluyen condiciones realistas de entrada, permisos, validación, persistencia, duplicados, estados y privacidad, según el área y los cinco requisitos específicos del ejemplo.

La herramienta solo actualiza títulos reconocidos del conjunto semillado cuando conservan literalmente sus criterios genéricos originales. No sobrescribe criterios personalizados. Es idempotente: una segunda ejecución no modifica requisitos ya enriquecidos. El cambio queda auditado.

No se crean ejecuciones ni se cambian estados, evidencias, duraciones o resultados. Las huellas de proyectos, releases, casos, suites, ciclos, ejecuciones, defectos, actividades, enlaces y requisitos —excluyendo únicamente el texto de aceptación autorizado— coinciden antes y después.

Se conserva `traceqa_traceqa-data`. Antes de modificar criterios se obtiene una copia SQL privada en `.local-review/prepublication-before.sql`, con permisos 600 y directorio 700, excluido de Git. No se ejecutan migraciones nuevas, vaciados ni `down -v` sobre desarrollo. Los registros de auditoría y avisos generados por las operaciones reales de revisión son cambios operativos esperados, no resultados de pruebas de la demo.

## 5. Quality Gates y aprobación de entregas

- La evaluación utiliza fracciones sin redondear y comparación decimal; el redondeo visual no puede convertir un incumplimiento en un aprobado. Se cubren, entre otros, 1999/2000 frente al 100 % y 1899/2000 frente al 95 %.
- Las pruebas obligatorias exigen siempre el 100 %, incluso frente a configuraciones antiguas con un límite inferior. La API rechaza un nuevo límite obligatorio menor que 100.
- Las releases no pueden rebajar los límites del proyecto ni sus límites vigentes. Tampoco pueden rebajarse los límites vigentes de un proyecto. No hay un procedimiento de excepción habilitado: esas solicitudes se rechazan.
- Configurar un cambio efectivo de criterios y aprobar en la misma operación se rechaza. Los criterios deben configurarse y auditarse antes.
- Un objeto `gates: {}` conserva la herencia del proyecto. No se transforma accidentalmente en un cambio de política. La normalización de un objeto equivalente no impide una aprobación legítima.
- La aprobación y la entrega exigen criterios cumplidos, alcance no vacío y evidencia de validación. Se prueban tanto el rechazo como la aprobación legítima.
- La revocación de una aprobación cuando cambia la calidad sigue operativa. Una entrega histórica mantiene su decisión registrada, conforme al modelo existente.

La release de demostración sigue bloqueada: cumple dos de los cinco criterios y falla aprobación, defectos críticos y trazabilidad. No se han cerrado defectos, alterado ejecuciones ni rebajado criterios para hacerla aparecer aprobada.

## 6. Identidad, idioma, temas y navegación

Los recursos corporativos no se rediseñan. Se comprueban nueve SVG vectoriales: trazados, sin raster ni Base64 incrustados, y derivados PNG con canal alfa. En cada ruta y combinación claro/oscuro se verifica que el logo correcto está cargado, con fondo transparente, sin sombra ni borde redondeado añadido a la imagen.

Se mantienen Releases y Quality Gates como tecnicismos reconocidos. Se unifican los roles y las etiquetas de entidad de auditoría en español, conservando los códigos del contrato API. Las fechas del historial contextual y del PDF de auditoría se presentan en formato local. Los registros históricos de auditoría conservan literalmente sus acciones originales; no se reescriben para cambiar códigos técnicos antiguos.

Una carrera detectada en la restauración podía devolver el modo claro al recargar inmediatamente después de elegir oscuro. La selección válida guardada en el navegador prevalece sobre una respuesta anterior del servidor durante la restauración. En un acceso nuevo se aplica la preferencia de la cuenta. Se descartan valores locales de apariencia inválidos.

La regresión recorre 17 rutas en 390, 768, 1440 y 1920 px, claro y oscuro: 136 combinaciones. Incluye Inicio, Proyectos, Requisitos, Casos, Suites, Ciclos, Ejecuciones, Defectos, Trazabilidad, Quality Gates, Releases, Cronograma, Integraciones, Informes, Auditoría, Perfil y Configuración. El modo Sistema se comprueba por separado.

Se comprueban filtros, ordenación, paginación, detalle, enlaces, formularios, persistencia tras recarga, contexto entre módulos, importación real de archivos y archivo con confirmación/Escape. Los criterios axe A/AA auditados no presentan infracciones en los escenarios comprobados. Se prueban teclado, foco en validación, mostrar/ocultar contraseña y movimiento reducido.

Se obtienen ocho imágenes temporales de escritorio, portátil, tableta y móvil, en claro y oscuro, y una de auditoría. Se inspeccionan personalmente. No se generan ni se entregan capturas definitivas. Las imágenes temporales se retiran; el manifiesto demuestra que las capturas históricas en `docs/screenshots` no cambian.

## 7. Exportaciones reales

Se descargan los ocho tipos de informe en PDF y Excel: 16 archivos reales, más una descarga filtrada de trazabilidad. El filtro produce una fila de detalle y conserva los indicadores del alcance completo, según el contrato documentado.

Los gráficos de PDF y Excel incluyen Aprobada, Fallida, Pendiente, En ejecución, Bloqueada y Omitida. Excel incorpora la hoja Distribución y concilia:

`planificadas = finalizadas + pendientes + en ejecución`

La fórmula del resumen es `=C9-C10-C13-'Distribución'!C10`; el cálculo independiente de sus celdas devuelve cero. Se conservan las métricas y se comprueba la imagen corporativa incorporada.

Los PDF se renderizan y se inspeccionan mediante vistas temporales de todas sus páginas. Se revisan además la primera página y la versión actualizada de auditoría. No se detectan páginas vacías ni bloques de texto fuera de página. Se conservan los PDF/XLSX de comprobación en `.local-review/exports`, fuera de Git; las previsualizaciones PNG se eliminan.

Evidencia: [metadatos, tamaños, huellas y comprobaciones de los 16 archivos](exports.json). La revisión estructural de Excel no equivale a apertura y recálculo nativos en Office.

## 8. Pruebas y auditorías ejecutadas

| Comprobación | Resultado final |
| --- | --- |
| Pytest / SQLite en memoria | 66 aprobadas |
| Pytest / PostgreSQL aislado | 66 aprobadas |
| Angular / Vitest | 26 aprobadas |
| Playwright, suite completa en serie | 45 aprobadas |
| Playwright adicional de Quality Gates | 1 aprobada |
| Playwright contra localhost:5194 | 1 aprobada, ciclo de sesión real |
| Navegación / temas / anchuras | 136 combinaciones aprobadas |
| ESLint, TypeScript, Prettier, Ruff y formato Python | Aprobados |
| Angular de producción e imágenes Docker | Compiladas correctamente |
| npm audit, completo y producción | Sin vulnerabilidades conocidas detectadas |
| pip-audit, producción y desarrollo tras corrección | Sin vulnerabilidades conocidas detectadas |
| pip-audit, herramientas de branding y revisión | Sin vulnerabilidades conocidas detectadas |
| Integridad de dominio y relaciones | Sin alteraciones no autorizadas; 691 relaciones verificadas |
| Exportaciones | 16 reales + filtro de detalle comprobados |
| Salud local | Web y API 200; recurso protegido sin sesión 401, no-store |

Se detecta un aviso de seguridad en pip 26.1.2 dentro de las herramientas de desarrollo. El informe repetía el mismo identificador en dos entradas. Se fija pip 26.2 en desarrollo, construcción y CI, y se verifica esa versión en el contenedor. El [aviso GHSA-qwm4-qh6w-59xr / CVE-2026-13346](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) identifica como corregidas las versiones 26.2.0 y posteriores; 26.2 es su representación normalizada. Las auditorías finales no mantienen ese aviso. No se ejecuta el workflow en GitHub.

Durante las iteraciones se detectan y corrigen la carrera de tema, el solapamiento de paneles y la normalización incorrecta de criterios vacíos. La primera comprobación adicional de acceso local coincidió con el reinicio del servicio y recibió una conexión rechazada; tras confirmar la salud del servicio, la repetición termina con una prueba aprobada. Se conserva el registro inicial en `local-auth-during-restart.txt`. También se registra una espera de renderizado agotada en una pasada con 44/45 aprobados; el snapshot de diagnóstico ya contenía el dashboard. No se atribuye una causa no demostrada a ese timeout. La pasada completa en serie, sin otras comprobaciones pesadas propias en paralelo, termina con 45 aprobadas. No se eliminan aserciones, no se aumentan los tiempos de espera durante esta revisión y no se convierten fallos funcionales en éxitos simulados. Se añade un registro de tiempos y estados de respuestas HTTP para futuros fallos, sin cuerpos, cabeceras ni credenciales.

Los puertos 5195/8095 estaban ocupados por otro proyecto. Se conserva ese servicio y se parametriza el entorno de pruebas de TraceQA para usar 15195/18095. Las bases de pruebas son efímeras y están separadas de desarrollo. Solo se cierran los servicios de pruebas propios al terminar.

Registros principales: [SQLite](pytest-sqlite.txt), [PostgreSQL](pytest-postgresql.txt), [Angular](angular-unit.txt), [E2E completo](playwright-final.txt), [E2E adicional de criterios](policy-e2e.txt), [acceso local](local-auth.txt), [compilación](angular-build.txt), [lint](frontend-lint.txt), [TypeScript](typescript.txt), [formato frontend](frontend-format.txt), [Ruff](python-lint.txt), [formato Python](python-format.txt).

Auditorías: [npm completo](audit-npm-all.json), [npm producción](audit-npm-production.json), [Python producción](audit-python-production.json), [Python desarrollo inicial](audit-python-dev-before.json), [Python desarrollo corregido](audit-python-dev-fixed.json), [branding](audit-branding.json), [revisión de documentos](audit-review.json).

## 9. Archivos editados en esta revisión

| Área | Archivos |
| --- | --- |
| Sesión y arranque | `frontend/src/app/core/api.ts`, `api.spec.ts`, `frontend/src/app/app.ts`, `app.html`; `backend/app/auth.py`, `main.py` |
| Apariencia | `frontend/src/app/core/theme.ts`, `theme.spec.ts` |
| Métricas y reglas de aprobación | `backend/app/quality.py`, `resources.py`, `schemas.py`; `frontend/src/app/features/dashboard.ts`, `dashboard.html`, `dashboard.spec.ts`, `gates.ts` |
| Detalles y cargas pendientes | `frontend/src/app/shared/matrix.ts`, `matrix.html`, `matrix.spec.ts`; `frontend/src/app/features/records.ts` |
| Terminología | `frontend/src/app/core/types.ts`, `frontend/src/app/features/audit.ts`, `settings.ts`, `settings.html`, `frontend/src/app/shared/editor.ts`, `editor.html` |
| Criterios sintéticos | `backend/app/demo_requirements.py`, `seed.py` |
| Informes | `backend/app/reports.py`, `backend/tests/test_branding.py` |
| Pruebas de API | `backend/tests/test_api.py` |
| Pruebas de navegador | `frontend/tests/session-security.spec.ts`, `navigation.spec.ts`, `traceqa.spec.ts`, `auth-refinement.spec.ts` |
| Herramientas verificables | `scripts/review_persisted.py`, `scripts/review_exports_live.py` |
| Construcción y auditoría | `backend/Dockerfile`, `backend/requirements-dev.txt`, `.github/workflows/ci.yml`, `compose.test.yml` |
| Privacidad y documentación | `.gitignore`, `README.md`, `SECURITY.md`, `docs/architecture/002-modelo-y-metricas.md`, este informe y sus evidencias |

No se modifican contraseñas, fuentes, tokens cromáticos, recursos de branding ni código de otros proyectos. No se editan dependencias dentro de `node_modules`. El inventario se refiere a esta revisión; los informes anteriores se conservan como evidencia histórica.

## 10. Límites y pendientes antes de una exposición pública

1. La aplicación sigue configurada para HTTP local. Un despliegue público requiere HTTPS, `COOKIE_SECURE=true`, origen de producción y gestión de secretos apropiada para ese entorno. No se ha realizado ni autorizado ese despliegue.
2. Una revocación hecha desde otro dispositivo se detecta en el cliente mediante foco/visibilidad y revalidación periódica de 30 segundos; no hay notificación push. El backend rechaza inmediatamente la sesión revocada. Una pestaña suspendida o sin red puede demorar la detección visual.
3. La revisión de accesibilidad automatizada y teclado usa Chromium. Quedan lector de pantalla, zoom nativo al 200 % y validación nativa en Safari/Firefox. No se afirma certificación WCAG.
4. Excel se comprueba estructuralmente y mediante conciliación independiente. No se ha ejecutado Microsoft Excel/LibreOffice nativo ni su motor de recálculo.
5. No se han realizado pruebas de carga, pentest externo ni restauración del backup en otro equipo. El cálculo de calidad conserva su arquitectura actual en memoria; no se inventan cifras de rendimiento.
6. Starlette emite un aviso de deprecación de su compatibilidad con httpx en el cliente de pruebas. No produce fallos; queda como mantenimiento de herramientas.
7. Los datos de demo conservan sus resultados sintéticos y su identificación. Las pruebas citadas verifican TraceQA. No hay integración externa simulada ni validación de un sistema de clientes real. Los resultados manuales siguen dependiendo de los datos registrados por personas autorizadas y de su auditoría.
8. No se habilita un procedimiento de excepción de Quality Gates. Mientras no exista uno explícito y autorizado, la API rechaza las rebajas de criterios vigentes y la aprobación con incumplimientos.

La aplicación local se deja en marcha con el volumen existente. No se generan capturas definitivas, no se crean commits y no se publica código.

Evidencias de cierre: [resumen verificable](summary.json), [recursos vectoriales](branding.json), [revisión visual temporal](visual-review.json), [capturas históricas conservadas](screenshots-preserved.json) y [auditoría de archivos privados](private-artifacts.json).
