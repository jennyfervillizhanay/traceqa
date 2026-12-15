# Seguridad de TraceQA

## Medidas aplicadas

- Contraseñas con Argon2id y credenciales iniciales aleatorias, fuera del código y de Git.
- Sesiones opacas aleatorias. Solo su hash se persiste; expiración de ocho horas y revocación por usuario.
- Cookie HttpOnly, SameSite=Strict, limitada a `/api`. `COOKIE_SECURE=true` para futuras instalaciones HTTPS.
- Comprobación CSRF en las operaciones autenticadas de escritura y validación de Origin.
- Limitación persistente de intentos por origen y correo: diez fallos en quince minutos.
- RBAC en backend y comprobación de pertenencia al proyecto en consultas, cambios, evaluaciones e informes.
- DTOs Pydantic con rechazo de campos extra y límites. ORM con consultas parametrizadas.
- Escape de texto en Angular y ReportLab. No se renderiza HTML introducido por usuarios.
- Límite del cuerpo de solicitud durante la lectura, incluso sin Content-Length, y límite de 2 MB en Nginx.
- XML mediante defusedxml, sin entidades externas. Importaciones validadas por lote y transaccionales.
- Neutralización de fórmulas de usuario en Excel, incluyendo prefijos tras espacios y tabulaciones.
- CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy y Permissions-Policy.
- CORS restringido y servicios web/API publicados únicamente en loopback. PostgreSQL sin puerto publicado.
- Contenedores web y API ejecutados como usuarios sin privilegios.
- Auditoría sin contraseñas ni tokens y sin endpoints de modificación del historial.
- Bases de pruebas separadas y protecciones para impedir usar bases PostgreSQL de nombre ajeno a `_test` en Pytest.

## Producción futura

La configuración actual es local HTTP. Una instalación pública necesitaría terminación TLS, cookies Secure, revisión de orígenes, gestión de secretos mediante un servicio apropiado, límites y rate limiting en el perímetro, políticas de copia y recuperación, monitorización, rotación de claves y revisión independiente de seguridad. La política CSP permite estilos inline por los estilos dinámicos de Angular y los gráficos; no permite scripts inline en la aplicación servida por Nginx.

El servicio usa un único rol de base de datos para migraciones y ejecución local. Separar el rol de migración del de aplicación y aplicar permisos mínimos en PostgreSQL antes de producción. La auditoría es inmutable para usuarios de la aplicación, pero un administrador de la base puede modificarla; no se implementa una cadena criptográfica externa.

No hay MFA, SSO, recuperación de contraseñas por correo, invitaciones por correo ni proveedor externo conectado. Las evidencias son texto/referencias, no un almacén de adjuntos. El rate limiting se aplica en base de datos y no sustituye una protección perimetral contra denegación de servicio.

No se afirma que la aplicación sea invulnerable. Las comprobaciones se limitan a la instalación de TraceQA y a sus datos de prueba autorizados.

## Comunicación de incidencias

No hay un canal público de seguridad configurado. Comunica los hallazgos a la propietaria del proyecto de forma privada, sin incluir contraseñas, cookies, tokens o datos personales en capturas o registros.

## Sincronización de la sesión en el cliente

Las respuestas 401 y los errores de sincronización CSRF invalidan el estado local, retiran usuario, contexto, indicadores y paneles, y bloquean la recuperación de datos por respuestas pendientes de una sesión anterior. Las respuestas API protegidas se sirven con Cache-Control: no-store. El servidor comunica la caducidad; el cliente retira la vista al alcanzarla. El cierre se propaga entre pestañas mediante un evento sin tokens ni credenciales.

Se revalida la sesión al recuperar el foco, al mostrar la ventana y cada 30 segundos. Una revocación externa no es una notificación push: la vista se retira al detectar el rechazo; el backend rechaza inmediatamente la sesión revocada. Una pestaña suspendida o sin red puede demorar la detección. La publicación externa requiere HTTPS y COOKIE_SECURE=true, configuración de origen de producción y una revisión del despliegue.
