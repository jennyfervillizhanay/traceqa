import { Component, inject, signal } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { Api } from "../core/api";
import { Icon } from "../shared/icon";
@Component({
  standalone: true,
  imports: [FormsModule, Icon],
  template: `
    <section class="page-heading">
      <div class="accented">
        <h1>Centro de informes</h1>
        <p>Comparte el estado de calidad con datos, contexto y evidencia.</p>
      </div>
      <span class="badge neutral">PDF y Excel</span>
    </section>
    <section class="panel report-filters">
      <h2>Alcance de la exportación</h2>
      <p class="muted">
        Se exporta el proyecto y la release seleccionados arriba. Los filtros se
        aplican al detalle del informe; los indicadores muestran el alcance
        completo y se identifican como tal.
      </p>
      <div class="filters">
        <label
          >Búsqueda en detalle<input
            [(ngModel)]="query"
            placeholder="Referencia o descripción" /></label
        ><label
          >Estado exacto<input
            [(ngModel)]="state"
            placeholder="Todos los estados" /></label
        ><label
          >Área (cobertura y matriz)<input
            [(ngModel)]="area"
            placeholder="Todas las áreas"
        /></label>
      </div>
    </section>
    <div class="reports-grid">
      @for (report of reports; track report[0]) {
        <article class="panel report-card">
          <span class="report-icon"><t-icon [name]="report[3]" /></span>
          <h2>{{ report[1] }}</h2>
          <p>{{ report[2] }}</p>
          <div class="inline-actions">
            <button
              [disabled]="busy() || !api.projectId()"
              (click)="download(report[0], 'pdf')"
            >
              <t-icon name="file-down" />PDF</button
            ><button
              [disabled]="busy() || !api.projectId()"
              (click)="download(report[0], 'xlsx')"
            >
              <t-icon name="sheet" />Excel
            </button>
          </div>
        </article>
      }
    </div>
  `,
})
export class Reports {
  api = inject(Api);
  busy = signal(false);
  query = "";
  state = "";
  area = "";
  reports = [
    [
      "executive",
      "Informe ejecutivo de calidad",
      "Indicadores, cobertura, riesgos y conclusión de preparación.",
      "chart-no-axes-combined",
    ],
    [
      "coverage",
      "Cobertura de requisitos",
      "Requisitos cubiertos, casos vinculados y resultados.",
      "file-check-2",
    ],
    [
      "execution",
      "Ejecución de pruebas",
      "Historial de resultados, entornos, duración y responsables.",
      "play",
    ],
    [
      "defects",
      "Informe de defectos",
      "Incidencias con severidad, prioridad, estado y relaciones.",
      "bug",
    ],
    [
      "traceability",
      "Matriz de trazabilidad",
      "Cobertura y relaciones del requisito a la release.",
      "network",
    ],
    [
      "gates",
      "Evaluación de Quality Gates",
      "Límites esperados, valores obtenidos y evidencia.",
      "shield-check",
    ],
    [
      "readiness",
      "Preparación de release",
      "Conclusión de entrega y criterios de salida pendientes.",
      "layers",
    ],
    [
      "audit",
      "Registro de auditoría",
      "Operaciones, usuarios, fechas y resultados del proyecto.",
      "history",
    ],
  ];
  async download(report: string, format: string) {
    this.busy.set(true);
    try {
      await this.api.download(report, format, {
        q: this.query,
        status: this.state,
        area: this.area,
      });
    } catch (e) {
      this.api.message(e);
    } finally {
      this.busy.set(false);
    }
  }
}
