export const ENTITY_LABELS: Record<string, string> = {
  projects: "Proyectos",
  requirements: "Requisitos",
  tests: "Casos de prueba",
  executions: "Ejecuciones",
  defects: "Defectos",
  releases: "Releases",
  activities: "Actividades",
  imports: "Importaciones",
  reports: "Informes",
  suites: "Suites",
  cycles: "Ciclos",
  users: "Usuarios",
  auth: "Autenticación",
  security: "Seguridad",
  profile: "Perfil",
};
export const ROLE_LABELS: Record<string, string> = {
  admin: "Administración",
  analyst: "Analista QA",
  viewer: "Consulta",
};
export interface User {
  id: number;
  email: string;
  name: string;
  surname: string;
  role: "admin" | "analyst" | "viewer";
  preferences: Preferences;
}
export interface Preferences {
  theme: "light" | "dark" | "system";
  language: "es-ES";
  timezone: string;
  date_format: string;
  notifications: boolean;
}
// Entity forms are metadata driven; API schemas validate each resource on the server.
export interface Entity {
  id: number;
  title: string;
  reference?: string;
  [key: string]: any;
}
export interface Page {
  items: Entity[];
  total: number;
  page: number;
  size: number;
}
export interface Gate {
  key: string;
  label: string;
  expected: number;
  actual: number;
  passed: boolean;
  operator: string;
  unit: string;
  evidence: string;
}
export interface Matrix {
  id: number;
  reference: string;
  title: string;
  area: string;
  status: string;
  priority: string;
  covered: boolean;
  test_count: number;
  execution_count: number;
  passed: number;
  approval: number;
  test_ids: number[];
  execution_ids: number[];
  defect_ids: number[];
  release_id: number;
}
export interface Snapshot {
  metrics: Record<string, number>;
  distribution: Record<string, number>;
  matrix: Matrix[];
  gates: Gate[];
  ready: boolean;
  priorities: Entity[];
  suites: {
    suite_id: number;
    planned: number;
    passed: number;
    failed: number;
  }[];
  trend: { id: number; date: string; status: string; test_case_id: number }[];
  orphan_tests: number[];
}
export interface Field {
  key: string;
  label: string;
  type?:
    | "text"
    | "textarea"
    | "number"
    | "date"
    | "checkbox"
    | "select"
    | "password"
    | "email";
  required?: boolean;
  options?: string[];
  relation?: string;
  multiple?: boolean;
  default?: unknown;
}
