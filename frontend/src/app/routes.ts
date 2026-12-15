import { Routes } from "@angular/router";
export const routes: Routes = [
  {
    path: "",
    loadComponent: () =>
      import("./features/dashboard").then((m) => m.Dashboard),
  },
  {
    path: "trazabilidad",
    loadComponent: () =>
      import("./features/traceability").then((m) => m.Traceability),
  },
  {
    path: "quality-gates",
    loadComponent: () => import("./features/gates").then((m) => m.Gates),
  },
  {
    path: "informes",
    loadComponent: () => import("./features/reports").then((m) => m.Reports),
  },
  {
    path: "perfil",
    loadComponent: () => import("./features/settings").then((m) => m.Settings),
  },
  {
    path: "configuracion",
    loadComponent: () => import("./features/settings").then((m) => m.Settings),
  },
  {
    path: "integraciones",
    loadComponent: () =>
      import("./features/integrations").then((m) => m.Integrations),
  },
  {
    path: "auditoria",
    loadComponent: () => import("./features/audit").then((m) => m.Audit),
  },
  {
    path: ":module",
    loadComponent: () => import("./features/records").then((m) => m.Records),
  },
  { path: "**", redirectTo: "" },
];
