# API REST e importaciones

Base: `/api/v1`. Especificación generada en `/api/openapi.json`; explorador local en `/api/docs`.

## Sesión y permisos

`POST /auth/login` recibe `email` y `password`. Devuelve el usuario público y un token CSRF, y establece la cookie HttpOnly de sesión. El frontend conserva el token CSRF en memoria. Toda escritura autenticada debe enviar `X-CSRF-Token`. `GET /auth/me` permite restaurarlo desde una sesión vigente.

`POST /auth/logout`, `PUT /auth/profile`, `PUT /auth/preferences`, `POST /auth/password`, `GET /auth/sessions` y `DELETE /auth/sessions/{id}` gestionan la cuenta propia.

Roles: `admin`, `analyst`, `viewer`. Los recursos de proyecto verifican pertenencia salvo para administración. Solo administración crea usuarios y proyectos; los usuarios de consulta no pueden crear, editar, archivar, importar ni evaluar. Los informes pueden descargarse con permiso de consulta.

## Recursos

`projects`, `releases`, `requirements`, `tests`, `suites`, `cycles`, `executions`, `defects`, `activities`.

- `GET /projects`: proyectos accesibles activos.
- `GET /{recurso}?project_id=1&release_id=1&q=texto&status=Aprobado&area=Cuentas&page=1&size=25&sort=id&direction=asc`: listado paginado; release/área/estado se aplican cuando el recurso los contiene.
- `GET /{recurso}/{id}`: detalle.
- `POST /{recurso}?project_id=1`: creación validada según recurso.
- `PUT /{recurso}/{id}`: sustitución de sus campos editables. Conserva IDs y metadatos de creación. Envía todos los campos que quieras conservar.
- `POST /{recurso}/{id}/archive`: archivo lógico; conserva relaciones e historial.
- `POST /requirements/{id}/links` con `test_case_id`: vinculación de caso.
- `GET /dashboard?project_id=1&release_id=1`: indicadores, distribución, matriz, criterios, defectos, suites e historial de resultados.
- `POST /releases/{id}/evaluate`: evaluación registrada en auditoría.
- `GET /audit?project_id=1&entity=requirements&entity_id=5&page=1`: historial de solo lectura.
- `GET /notifications`, `POST /notifications/{id}/read`: avisos de la cuenta actual.
- `GET /users`, `POST /users`: administración. Crear un usuario requiere nombre, correo, contraseña de al menos doce caracteres, rol y `project_ids`.

Los campos exactos de cada recurso están definidos en `backend/app/schemas.py`. Los campos desconocidos se rechazan. Las relaciones inválidas devuelven 422. Las transiciones o decisiones bloqueadas devuelven 409. Un proyecto ajeno devuelve 404. La ausencia de sesión devuelve 401 y la falta de permiso 403.

Ejemplo de requisito:

```json
{
  "title": "Seguimiento de solicitudes",
  "description": "Consultar el estado de cada solicitud del cliente.",
  "release_id": 1,
  "area": "Servicios",
  "kind": "Funcional",
  "priority": "Alta",
  "status": "Borrador",
  "owner": "Responsable QA",
  "acceptance": "Mostrar el estado actualizado.\nNotificar los cambios."
}
```

## Importación

`POST /imports/results?release_id=1`, con cookie y CSRF, admite cuerpo `application/json`, `application/xml` o `text/xml`.

```json
{
  "release_id": 1,
  "results": [
    {"test_case_id": 1, "status": "Aprobada", "duration": 1.2, "actual": "Comportamiento esperado"},
    {"test_case_id": 2, "status": "Fallida", "duration": 0.8, "actual": "Validación rechazada"}
  ]
}
```

JUnit debe usar IDs estables:

```xml
<testsuite name="Portal de Clientes">
  <testcase name="TC-1" time="1.2" />
  <testcase name="TC-2" time="0.8"><failure message="Validación rechazada" /></testcase>
</testsuite>
```

`failure` y `error` producen Fallida; `skipped`, Omitida. Cada caso debe existir en el proyecto. No se infieren correspondencias a partir del nombre de una prueba externa. Máximo 1.000 resultados, sin IDs duplicados por lote y 2 MB por solicitud. Si falla una fila, no se guarda ninguna ejecución del lote. La auditoría registra el rechazo sin conservar el contenido del archivo.

El archivo `examples/github-actions-import.yml` es una plantilla desactivada. No conecta GitHub con localhost: requiere una instalación accesible por el runner, una sesión autorizada y gestión adecuada de secretos. No hay tokens de GitHub guardados en TraceQA.

## Informes

`GET /reports/{tipo}.{formato}?project_id=1&release_id=1&q=texto&status=Estado&area=Área`.

Tipos: `executive`, `coverage`, `execution`, `defects`, `traceability`, `gates`, `readiness`, `audit`. Formatos: `pdf`, `xlsx`.

La respuesta incluye Content-Disposition para descarga. El acceso y los filtros se validan en servidor. Cada informe distingue el alcance completo de indicadores de los filtros de filas de detalle.
