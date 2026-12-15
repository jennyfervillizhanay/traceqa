import { Component, computed, inject, signal } from "@angular/core";
import { Api } from "../core/api";
import { Entity } from "../core/types";
import { LocalDate } from "./local-date";
@Component({
  selector: "t-execution-analysis",
  standalone: true,
  imports: [LocalDate],
  template: `@if (api.snapshot(); as s) {
    <div class="analysis-grid">
      <section class="panel">
        <h2>Distribución por suite</h2>
        <p class="footnote">
          Último resultado por caso en el alcance seleccionado.
        </p>
        @for (suite of s.suites; track suite.suite_id) {
          <div class="suite-row">
            <div>
              <strong>{{ suiteName(suite.suite_id) }}</strong><span
                >{{ suite.passed }} aprobadas · {{ suite.failed }} fallidas /
                {{ suite.planned }} casos</span
              >
            </div>
            <div class="suite-track">
              <span
                class="suite-passed"
                [style.width.%]="
                  suite.planned ? (suite.passed / suite.planned) * 100 : 0
                "
              ></span
              ><span
                class="suite-failed"
                [style.width.%]="
                  suite.planned ? (suite.failed / suite.planned) * 100 : 0
                "
              ></span>
            </div>
          </div>
        } @empty {
          <p class="empty">No hay casos planificados.</p>
        }
      </section>
      <section class="panel">
        <h2>Tendencia de resultados</h2>
        <p class="footnote">
          Intentos con veredicto dentro de los últimos
          {{ s.trend.length }} registros. Los reintentos cuentan como
          ejecuciones independientes.
        </p>
        <div
          class="table-scroll"
          tabindex="0"
          role="region"
          aria-label="Tabla con desplazamiento"
        >
          <table>
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Aprobadas</th>
                <th>Fallidas</th>
                <th>Aprobación</th>
              </tr>
            </thead>
            <tbody>
              @for (day of days(); track day.date) {
                <tr>
                  <td>{{ day.date | localDate }}</td>
                  <td class="positive">{{ day.passed }}</td>
                  <td class="negative">{{ day.failed }}</td>
                  <td>{{ day.approval }} %</td>
                </tr>
              } @empty {
                <tr>
                  <td colspan="4" class="empty">
                    Sin resultados con veredicto.
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
        <p class="footnote">
          Análisis de fallos: {{ s.metrics["failed"] }} casos tienen como último
          resultado Fallida. Consulta Defectos para seguir su resolución.
        </p>
      </section>
    </div>
  }`,
})
export class ExecutionAnalysis {
  api = inject(Api);
  suites = signal<Entity[]>([]);
  days = computed(() => {
    const grouped = new Map<
      string,
      { date: string; passed: number; failed: number; approval: number }
    >();
    for (const result of this.api.snapshot()?.trend || []) {
      if (!["Aprobada", "Fallida"].includes(result.status)) continue;
      const date = result.date.slice(0, 10);
      const day = grouped.get(date) || {
        date,
        passed: 0,
        failed: 0,
        approval: 0,
      };
      if (result.status === "Aprobada") day.passed++;
      else day.failed++;
      day.approval =
        Math.round((day.passed / (day.passed + day.failed)) * 1000) / 10;
      grouped.set(date, day);
    }
    return [...grouped.values()];
  });
  ngOnInit() {
    this.api
      .get<{ items: Entity[] }>("suites", {
        project_id: this.api.projectId(),
        size: 200,
      })
      .then((r) => this.suites.set(r.items))
      .catch((e) => this.api.message(e));
  }
  suiteName(id: number) {
    return this.suites().find((s) => s.id === id)?.title || "Sin suite";
  }
}
