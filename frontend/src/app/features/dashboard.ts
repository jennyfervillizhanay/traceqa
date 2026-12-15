import { LocalDate } from "../shared/local-date";
import { Component, computed, inject, signal } from "@angular/core";
import { DecimalPipe } from "@angular/common";
import { RouterLink } from "@angular/router";
import { Api } from "../core/api";
import { Icon } from "../shared/icon";
import { Badge } from "../shared/badge";
import { MatrixTable } from "../shared/matrix";
import { Entity } from "../core/types";
@Component({
  standalone: true,
  imports: [LocalDate, DecimalPipe, RouterLink, Icon, Badge, MatrixTable],
  templateUrl: "./dashboard.html",
})
export class Dashboard {
  api = inject(Api);
  activity = signal<Entity[]>([]);
  stages = signal<Entity[]>([]);
  release = computed(() =>
    this.api.releases().find((r) => r.id === this.api.releaseId()),
  );
  ngOnInit() {
    this.api
      .get<{ items: Entity[] }>("activities", {
        ...this.api.context(),
        size: 200,
        sort: "start_date",
      })
      .then((r) => this.stages.set(r.items))
      .catch((e) => this.api.message(e));
    this.api
      .get<{ items: Entity[] }>("audit", { project_id: this.api.projectId() })
      .then((r) => this.activity.set(r.items.slice(0, 5)))
      .catch((e) => this.api.message(e));
  }
  passedGates() {
    return this.api.snapshot()?.gates.filter((g) => g.passed).length || 0;
  }
  otherStates() {
    const values = this.api.snapshot()?.distribution;
    return (
      (values?.["Bloqueada"] || 0) +
      (values?.["Omitida"] || 0) +
      (values?.["En ejecución"] || 0)
    );
  }
  distributionDescription() {
    const values = this.api.snapshot()?.distribution || {};
    const labels = [
      ["Aprobada", "Aprobadas"],
      ["Fallida", "Fallidas"],
      ["Pendiente", "Pendientes"],
      ["En ejecución", "En ejecución"],
      ["Bloqueada", "Bloqueadas"],
      ["Omitida", "Omitidas"],
    ] as const;
    return labels
      .map(([state, label]) => `${label}: ${values[state] || 0}`)
      .join("; ");
  }

  donut() {
    const s = this.api.snapshot();
    if (!s || !s.metrics["planned"])
      return "conic-gradient(var(--border) 0% 100%)";
    const p = (s.metrics["passed"] / s.metrics["planned"]) * 100;
    const f = p + (s.metrics["failed"] / s.metrics["planned"]) * 100;
    return `conic-gradient(var(--success) 0% ${p}%,var(--danger) ${p}% ${f}%,var(--chart-pending) ${f}% 100%)`;
  }
}
