# Modelo de datos y definiciones de indicadores

```mermaid
erDiagram
    PROJECT ||--o{ MEMBERSHIP : autoriza
    USER ||--o{ MEMBERSHIP : pertenece
    USER ||--o{ SESSION : inicia
    PROJECT ||--o{ RELEASE : contiene
    RELEASE ||--o{ REQUIREMENT : delimita
    REQUIREMENT ||--o{ REQUIREMENT_TEST : enlaza
    TEST_CASE ||--o{ REQUIREMENT_TEST : cubre
    SUITE ||--o{ TEST_CASE : agrupa
    RELEASE ||--o{ CYCLE : planifica
    CYCLE ||--o{ EXECUTION : contiene
    TEST_CASE ||--o{ EXECUTION : ejecuta
    REQUIREMENT ||--o{ DEFECT : afecta
    TEST_CASE ||--o{ DEFECT : detecta
    RELEASE ||--o{ DEFECT : incluye
    RELEASE ||--o{ ACTIVITY : planifica
    PROJECT ||--o{ AUDIT : registra
    USER ||--o{ NOTIFICATION : recibe
```

Las claves foráneas impiden referencias a entidades inexistentes. La API comprueba adicionalmente que las relaciones pertenezcan al mismo proyecto y que ciclos, requisitos de defectos y dependencias sean de la misma release cuando corresponde. No permite ciclos en las dependencias de actividades.

Las entidades se archivan, conservando el historial. Los índices cubren proyecto, release, relaciones frecuentes, sesiones y fechas de auditoría. Los identificadores internos son únicos y las referencias visibles combinan el prefijo de entidad con el ID, por ejemplo `REQ-005`.

## Un único cálculo de calidad

`backend/app/quality.py` es la fuente de los indicadores para dashboard, Quality Gates e informes.

- Requisitos: activos del proyecto y, cuando se selecciona, de la release.
- Cobertura: requisitos con al menos un caso activo vinculado / requisitos activos.
- Casos planificados de una release: casos activos vinculados a sus requisitos o con ejecuciones registradas en esa release. En la visión de proyecto se incluyen todos los casos activos, también los huérfanos.
- Resultado actual: última ejecución activa de cada caso en el alcance, ordenada por fecha e ID.
- Ejecutadas: resultados Aprobada, Fallida, Bloqueada y Omitida. Pendiente y En ejecución no cuentan como finalizados.
- Aprobación: Aprobadas / (Aprobadas + Fallidas). Se excluyen resultados sin veredicto; el informe identifica este denominador.
- Progreso: casos finalizados / casos planificados.
- Trazabilidad: requisitos con casos vinculados y al menos una ejecución finalizada / requisitos activos.
- Pruebas obligatorias: casos obligatorios cuyo último resultado es Aprobada / casos obligatorios. Sin casos obligatorios, este criterio se considera satisfecho; una release vacía no puede aprobarse.
- Defectos abiertos: todos los activos cuyo estado no sea Cerrado. Incluye Resuelto pendiente de cierre.
- Críticos: defectos abiertos de severidad Crítica, independientemente de su prioridad.

Los valores se redondean a un decimal para su visualización. Los límites de Quality Gates se evalúan contra las fracciones sin redondear, con comparación decimal. Se configuran por proyecto; una release puede reforzarlos, pero no rebajarlos. Los criterios vigentes tampoco pueden relajarse posteriormente en el proyecto ni en la release mientras no exista un procedimiento de excepción autorizado. Las pruebas obligatorias exigen siempre el 100 %. No hay un procedimiento de excepción habilitado. Los criterios deben configurarse y auditarse antes de aprobar: no se permite modificarlos y aprobar en la misma operación.

La aprobación o entrega exige cumplir los cinco criterios y aportar evidencia. Si nuevos datos hacen incumplir los criterios de una release Aprobada, se devuelve a En calidad y se registra la revocación. Una entrega histórica mantiene su decisión registrada; los indicadores actuales se recalculan con sus datos activos. Los estados de defecto siguen transiciones explícitas: Abierto → En análisis/En progreso; En análisis → En progreso/Resuelto; En progreso → En análisis/Resuelto; Resuelto → Cerrado/Reabierto; Cerrado → Reabierto; Reabierto → En análisis/En progreso.

Los filtros de informes actúan sobre las filas de detalle de su tipo. Los indicadores y la conclusión conservan el alcance completo de proyecto/release y el documento lo declara junto a los filtros, para evitar que un filtro oculte un bloqueo de calidad.

## Bases de porcentaje visibles

La tarjeta de ejecución muestra finalizadas / planificadas. La tarjeta Aprobadas muestra aprobadas / finalizadas. El diagrama de distribución muestra cada estado / planificadas. La tasa de aprobación de Quality Gates e informes conserva el denominador con veredicto: aprobadas / (aprobadas + fallidas). Bloqueada y Omitida cuentan como finalizadas, pero no aportan veredicto. Los textos de interfaz e informes identifican cada base.

Excel incluye los seis estados en Distribución y concilia planificadas = finalizadas + pendientes + en ejecución. La matriz conserva el último resultado activo por caso y muestra aprobadas / casos finalizados vinculados al requisito.
