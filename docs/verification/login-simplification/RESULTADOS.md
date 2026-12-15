# Login simplificado y verificación de autenticación

Revisión cerrada el 12/12/2026, Europe/Madrid. Trabajo sobre TraceQA existente, sin publicación en GitHub. Aplicación local: http://localhost:5194.

## Resultado visual

Una tarjeta blanca de hasta 440 px, centrada horizontal y verticalmente, con borde discreto, sombra suave y fondo ambiental blanco/azul claro. Solo contiene el logotipo TraceQA sin subtítulo, «Iniciar sesión», correo, contraseña, mostrar/ocultar contraseña, error cuando corresponde y botón «Acceder». El copyright queda fuera de la tarjeta.

Se elimina el diseño de dos paneles, todos sus textos descriptivos, el selector de apariencia, la enumeración del flujo y la ilustración isométrica. El acceso conserva una apariencia clara aunque haya una preferencia oscura guardada. El sistema claro/oscuro/sistema permanece dentro de Configuración y se aplica después del acceso según la preferencia del usuario. No se modifican el dashboard ni los demás módulos.

Captura final real de localhost:5194 (evidencia conservada localmente). Se obtienen además ocho capturas en escritorio 1920 × 1080, portátil 1366 × 900, tableta 768 × 1024 y móvil 390 × 844, con preferencias previas clara y oscura. Se inspeccionan personalmente las composiciones de los cuatro tamaños. Se comprueba matemáticamente que el centro de la tarjeta coincide con el centro de la ventana con una tolerancia inferior a 2 px, sin desbordamiento horizontal.

## Diagnóstico del acceso y causa reproducida

Antes de modificar el código se comprueban los archivos privados, el contenedor en ejecución, PostgreSQL, el hash y los dos caminos de acceso:

- `.local-credentials` y `.env` contienen la misma contraseña; los valores no se imprimen ni se incluyen en el informe.
- La variable del contenedor API coincide con el archivo privado.
- El administrador existe, está activo, tiene rol de administración y su hash Argon2id valida la contraseña del archivo privado.
- El endpoint directo en 8094 y el proxy frontend en 5194 devuelven 200, crean la cookie y permiten consultar `/auth/me`.
- El login anterior también admite la escritura manual de las credenciales vigentes, conserva la sesión tras recargar y permite cerrarla.
- La inicialización de usuarios solo crea los datos cuando no hay usuarios; no resetea contraseñas ni datos al reiniciar. No se altera este comportamiento.

Por tanto, **no se reproduce un rechazo del backend ni una desincronización de la contraseña vigente**. No se fuerza otra rotación ni se cambian credenciales que ya están sincronizadas. Las contraseñas anteriores quedaron invalidadas en la rotación documentada en la revisión previa; el acceso comprobado utiliza exclusivamente las credenciales actuales del archivo privado.

Sí se reproduce un defecto del formulario: al simular que el navegador rellena los valores sin emitir eventos `input`, los campos muestran contenido pero los controles reactivos de Angular siguen vacíos. Pulsar el botón muestra un error de validación y no envía ninguna solicitud de autenticación. La evidencia anterior al cambio está en autofill-before.json (evidencia conservada localmente).

La corrección lee `FormData` del formulario nativo al enviar y sincroniza los controles **antes de ejecutar todas sus validaciones existentes**. Se añaden los atributos `name`, `autocomplete="username"` y `autocomplete="current-password"`, con correo sin autocapitalización. La contraseña se conserva literalmente; no se recorta ni normaliza. No se añaden accesos alternativos ni se modifica el hash, la política, los endpoints o las cookies.

El escenario corregido se valida con una prueba unitaria y con Playwright contra el entorno aislado y la aplicación local. Esto prueba el caso de autocompletado sin eventos; no confirma que fuese el mecanismo exacto del incidente observado por el usuario. No se atribuye sin evidencia un fallo a PostgreSQL o a una contraseña desincronizada.

Evidencias de diagnóstico: archivos y endpoints (evidencia conservada localmente), PostgreSQL y entorno (evidencia conservada localmente), login manual anterior (evidencia conservada localmente).

## Resultados verificables

| Comprobación | Resultado |
| --- | --- |
| Angular/Vitest | 16 pruebas aprobadas |
| Playwright, entorno aislado | 40 pruebas aprobadas en una ejecución completa, sin reintentos, en 1,3 min |
| Playwright, aplicación real 5194 | 2 pruebas aprobadas: ciclo de sesión y autocompletado sin eventos |
| Navegación general | 17 rutas × 4 anchos × 2 preferencias de tema = 136 combinaciones aprobadas |
| Acceso responsive y axe-core | 8 combinaciones aprobadas, sin infracciones detectadas en los criterios A/AA auditados |
| Sesión | Contraseña incorrecta → 401; correcta → 200; recarga y nueva pestaña conservan la sesión; logout elimina cookie y `/me` devuelve 401 |
| Cookie | HttpOnly, SameSite Strict y ruta `/api` comprobadas |
| Teclado | Foco en errores, orden correo → contraseña → mostrar/ocultar → Acceder y activación mediante teclado comprobados |
| Autocompletado | Atributos estándar y envío con valores DOM sin eventos comprobados |
| Apariencia | Acceso claro con preferencias clara/oscura; temas de Configuración y modo sistema siguen pasando la regresión |
| Consola | Sin excepciones JavaScript ni errores inesperados en los escenarios de acceso; los 401 esperados del diagnóstico/validación se distinguen de errores inesperados |
| Movimiento reducido | Transiciones desactivadas con `prefers-reduced-motion` |
| Compilación de producción | Aprobada, incluida la imagen web de Docker |
| ESLint, TypeScript y Ruff de los scripts modificados | Aprobados |
| Logotipo | SVG real de trazados, sin `<image>`, Base64, recursos externos ni subtítulo; derivado PNG RGBA transparente |
| Secretos | Archivos privados ignorados por Git, permisos 600 y auditoría de artefactos sin coincidencias de secretos locales |

Registros: [Playwright completo](playwright.txt), [Playwright local](playwright-local.txt), [unitarias](unit.txt), [compilación](production-build.txt), [ESLint](eslint.txt), [TypeScript](typescript.txt), [marca](branding.json), [auditoría de secretos](private-artifacts.json), servicio y captura final (evidencia conservada localmente).

La revisión automatizada de accesibilidad y teclado no equivale a una certificación WCAG ni a pruebas nativas con todos los gestores de contraseñas o lectores de pantalla. El caso sin eventos se simula de forma explícita; no se afirma haber controlado la interfaz de autocompletado nativa de Safari/Chrome.

## Archivos de esta revisión

| Archivo o grupo | Cambio |
| --- | --- |
| `frontend/src/app/features/auth/login.html` | Único formulario y copyright exterior; atributos de autocompletado |
| `frontend/src/app/features/auth/login.css` | Estilos encapsulados de la tarjeta centrada; sustituyen por completo los estilos anteriores |
| `frontend/src/app/features/auth/login.ts` | Sincronización de valores nativos antes de validar; retirada del selector de apariencia y su lógica |
| `frontend/src/app/features/auth/login.spec.ts` | Regresión del autocompletado y validaciones |
| `frontend/tests/auth-refinement.spec.ts` | Diseño, centrado, accesibilidad, teclado, errores, carga y ciclo real de sesión |
| `frontend/tests/navigation.spec.ts`, `traceqa.spec.ts` | Selectores del botón actualizados a «Acceder», conservando los flujos y sus aserciones |
| `frontend/public/branding/traceqa-signin.svg`, `.png` | Variante compacta del isotipo y nombre, sin subtítulo; el resto de logos de la aplicación se mantiene |
| `backend/assets/branding/traceqa-signin.png` | Copia generada por el empaquetado común de branding; no modifica los informes ni el backend |
| `scripts/build_branding.py`, `scripts/rasterize-brand.mjs`, guía de branding | Regeneración reproducible de la nueva variante |
| `scripts/assets.py` y siete iconos retirados | Retirada de mail, lock-keyhole, sun, moon, monitor, log-in y circle-alert, incorporados para el acceso anterior y sin referencias en el código actual |
| `README.md`, este informe y sus evidencias | Documentación del estado actual y de los resultados |

Se eliminan `workflow-illustration.ts` y `workflow-illustration.svg`, usados exclusivamente por el acceso anterior. No se editan dependencias de `node_modules`, modelos, migraciones, lógica del dashboard ni funcionalidades de otros módulos. Los archivos privados de credenciales no requieren modificación.

Los servicios de pruebas se cierran al terminar y la aplicación local permanece en marcha, conservando el volumen de PostgreSQL existente.
