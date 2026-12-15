import { Field } from "./types";
const text = (key: string, label: string, required = false): Field => ({
  key,
  label,
  required,
});
const long = (key: string, label: string): Field => ({
  key,
  label,
  type: "textarea",
});
const select = (
  key: string,
  label: string,
  options: string[],
  value?: string,
): Field => ({
  key,
  label,
  type: "select",
  options,
  default: value || options[0],
});
const relation = (
  key: string,
  label: string,
  resource: string,
  required = false,
  multiple = false,
): Field => ({
  key,
  label,
  type: "select",
  relation: resource,
  required,
  multiple,
});
const priority = () =>
  select(
    "priority",
    "Prioridad",
    ["Baja", "Media", "Alta", "Crítica"],
    "Media",
  );
const release = () => relation("release_id", "Release", "releases", true);
const owner = () => text("owner", "Responsable");
const base = () => [
  text("title", "Título", true),
  long("description", "Descripción"),
  owner(),
];
const executionStatuses = [
  "Pendiente",
  "En ejecución",
  "Aprobada",
  "Fallida",
  "Bloqueada",
  "Omitida",
];
export interface ModuleConfig {
  resource: string;
  title: string;
  singular: string;
  description: string;
  icon: string;
  fields: Field[];
  columns: [string, string][];
}
export const modules: Record<string, ModuleConfig> = {
  proyectos: {
    resource: "projects",
    title: "Proyectos",
    singular: "proyecto",
    description: "Organiza los espacios de trabajo y sus responsables.",
    icon: "folder-kanban",
    fields: [
      ...base(),
      select("status", "Estado", ["Activo", "En pausa", "Completado"]),
      { key: "target_date", label: "Fecha objetivo", type: "date" },
    ],
    columns: [
      ["title", "Proyecto"],
      ["owner", "Responsable"],
      ["status", "Estado"],
      ["target_date", "Fecha objetivo"],
    ],
  },
  requisitos: {
    resource: "requirements",
    title: "Requisitos",
    singular: "requisito",
    description:
      "Define el alcance, los criterios de aceptación y la cobertura.",
    icon: "file-text",
    fields: [
      ...base(),
      release(),
      text("area", "Área funcional", true),
      select("kind", "Tipo", ["Funcional", "No funcional"]),
      priority(),
      select("status", "Estado", [
        "Borrador",
        "En revisión",
        "Aprobado",
        "Rechazado",
      ]),
      long("acceptance", "Criterios de aceptación"),
    ],
    columns: [
      ["title", "Descripción"],
      ["area", "Área"],
      ["priority", "Prioridad"],
      ["status", "Estado"],
      ["owner", "Responsable"],
    ],
  },
  pruebas: {
    resource: "tests",
    title: "Casos de prueba",
    singular: "caso de prueba",
    description:
      "Diseña pruebas verificables y relaciónalas con los requisitos.",
    icon: "flask-conical",
    fields: [
      ...base(),
      relation("suite_id", "Suite", "suites"),
      select("kind", "Tipo de prueba", ["Manual", "Automatizada"]),
      priority(),
      long("preconditions", "Precondiciones"),
      long("steps", "Pasos de la prueba"),
      long("expected", "Resultado esperado"),
      relation(
        "requirement_ids",
        "Requisitos relacionados",
        "requirements",
        false,
        true,
      ),
      { key: "mandatory", label: "Prueba obligatoria", type: "checkbox" },
    ],
    columns: [
      ["title", "Caso de prueba"],
      ["kind", "Tipo"],
      ["priority", "Prioridad"],
      ["suite_id", "Suite"],
      ["owner", "Responsable"],
    ],
  },
  suites: {
    resource: "suites",
    title: "Suites de pruebas",
    singular: "suite",
    description: "Agrupa los casos por propósito de validación.",
    icon: "folders",
    fields: base(),
    columns: [
      ["title", "Suite"],
      ["description", "Descripción"],
      ["owner", "Responsable"],
    ],
  },
  ciclos: {
    resource: "cycles",
    title: "Ciclos de ejecución",
    singular: "ciclo",
    description: "Organiza las campañas de pruebas por entorno y release.",
    icon: "repeat-2",
    fields: [
      ...base(),
      release(),
      text("environment", "Entorno", true),
      select("status", "Estado", executionStatuses),
    ],
    columns: [
      ["title", "Ciclo"],
      ["environment", "Entorno"],
      ["status", "Estado"],
      ["release_id", "Release"],
    ],
  },
  ejecuciones: {
    resource: "executions",
    title: "Ejecuciones de pruebas",
    singular: "ejecución",
    description:
      "Registra resultados, duración, entorno y evidencias de cada prueba.",
    icon: "play",
    fields: [
      ...base(),
      release(),
      relation("test_case_id", "Caso de prueba", "tests", true),
      relation("cycle_id", "Ciclo", "cycles"),
      select("status", "Resultado", executionStatuses),
      text("environment", "Entorno", true),
      {
        key: "duration",
        label: "Duración (segundos)",
        type: "number",
        default: 0,
      },
      long("expected", "Resultado esperado"),
      long("actual", "Resultado obtenido"),
      long("evidence", "Evidencias y referencias"),
    ],
    columns: [
      ["title", "Prueba"],
      ["test_case_id", "Caso"],
      ["status", "Resultado"],
      ["environment", "Entorno"],
      ["duration", "Duración (s)"],
    ],
  },
  defectos: {
    resource: "defects",
    title: "Defectos",
    singular: "defecto",
    description:
      "Prioriza incidencias y sigue su resolución con contexto y evidencia.",
    icon: "bug",
    fields: [
      ...base(),
      release(),
      relation("requirement_id", "Requisito", "requirements"),
      relation("test_case_id", "Caso de prueba", "tests"),
      select(
        "severity",
        "Severidad",
        ["Baja", "Media", "Alta", "Crítica"],
        "Media",
      ),
      priority(),
      select("status", "Estado", [
        "Abierto",
        "En análisis",
        "En progreso",
        "Resuelto",
        "Cerrado",
        "Reabierto",
      ]),
      long("steps", "Pasos de reproducción"),
      long("expected", "Resultado esperado"),
      long("actual", "Resultado obtenido"),
      long("evidence", "Evidencias y referencias"),
    ],
    columns: [
      ["title", "Descripción"],
      ["severity", "Severidad"],
      ["priority", "Prioridad"],
      ["status", "Estado"],
      ["owner", "Responsable"],
    ],
  },
  releases: {
    resource: "releases",
    title: "Releases",
    singular: "release",
    description:
      "Evalúa la calidad, documenta las decisiones y prepara las entregas.",
    icon: "layers",
    fields: [
      ...base(),
      text("version", "Versión", true),
      select("status", "Estado", [
        "En preparación",
        "En pruebas",
        "En calidad",
        "Aprobada",
        "Entregada",
      ]),
      { key: "target_date", label: "Fecha objetivo", type: "date" },
      long("evidence", "Evidencias de validación"),
    ],
    columns: [
      ["version", "Versión"],
      ["title", "Alcance"],
      ["status", "Estado"],
      ["target_date", "Fecha objetivo"],
      ["owner", "Responsable"],
    ],
  },
  cronograma: {
    resource: "activities",
    title: "Cronograma de la entrega",
    singular: "actividad",
    description: "Planifica actividades, dependencias, fechas y progreso.",
    icon: "calendar-range",
    fields: [
      ...base(),
      release(),
      {
        key: "start_date",
        label: "Fecha de inicio",
        type: "date",
        required: true,
      },
      {
        key: "target_date",
        label: "Fecha final",
        type: "date",
        required: true,
      },
      { key: "progress", label: "Progreso (%)", type: "number", default: 0 },
      relation("dependency_id", "Depende de", "activities"),
    ],
    columns: [
      ["title", "Actividad"],
      ["start_date", "Inicio"],
      ["target_date", "Fin"],
      ["progress", "Progreso (%)"],
      ["dependency_id", "Dependencia"],
    ],
  },
};
