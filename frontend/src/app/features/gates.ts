import { Component, inject, signal } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { Api } from "../core/api";
import { Entity } from "../core/types";
import { Badge } from "../shared/badge";
import { Icon } from "../shared/icon";
@Component({
  standalone: true,
  imports: [FormsModule, Badge, Icon],
  template: `
    <section class="page-heading">
      <div class="accented">
        <h1>Quality Gates</h1>
        <p>Criterios de salida verificables para decidir con evidencia.</p>
      </div>
      @if (api.user()?.role !== "viewer") {
        <button
          class="primary"
          [disabled]="!api.releaseId() || busy()"
          (click)="evaluate()"
        >
          <t-icon name="shield-check" />Evaluar release
        </button>
      }
    </section>
    @if (api.snapshot(); as s) {
      <div class="gate-banner large" [class.ready]="s.ready">
        <t-icon [name]="s.ready ? 'shield-check' : 'triangle-alert'" />
        <div>
          <strong>{{
            s.ready ? "Criterios cumplidos" : "Entrega bloqueada"
          }}</strong><span
            >{{ passed() }} de {{ s.gates.length }} criterios cumplidos. La
            aprobación requiere cumplir todos y registrar evidencia de
            validación.</span
          >
        </div>
      </div>
      <section class="panel">
        <div class="section-title">
          <h2>Evaluación del alcance seleccionado</h2>
          <span class="muted">Cálculo sobre datos persistidos</span>
        </div>
        <div
          class="table-scroll"
          tabindex="0"
          role="region"
          aria-label="Tabla con desplazamiento"
        >
          <table>
            <thead>
              <tr>
                <th>Criterio obligatorio</th>
                <th>Valor esperado</th>
                <th>Obtenido</th>
                <th>Resultado</th>
                <th>Evidencia</th>
              </tr>
            </thead>
            <tbody>
              @for (g of s.gates; track g.key) {
                <tr>
                  <td>{{ g.label }}</td>
                  <td>{{ g.operator }} {{ g.expected }}{{ g.unit }}</td>
                  <td>
                    <strong>{{ g.actual }}{{ g.unit }}</strong>
                  </td>
                  <td>
                    <t-badge [text]="g.passed ? 'Cumple' : 'No cumple'" />
                  </td>
                  <td class="muted">{{ g.evidence }}</td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      </section>
      @if (api.user()?.role !== "viewer") {
        <section class="panel settings-panel">
          <h2>Configurar límites</h2>
          <p class="muted">
            {{
              api.releaseId()
                ? "Estos límites se aplicarán a la release seleccionada."
                : "Estos límites serán los valores predeterminados del proyecto."
            }}
          </p>
          <p class="muted">
            Las pruebas obligatorias exigen un 100 %. Los límites de release
            pueden reforzar los del proyecto; no hay excepciones habilitadas.
          </p>
          <form (ngSubmit)="save()" class="form-grid">
            @for (g of s.gates; track g.key) {
              <label
                >{{ g.label }}{{ g.key === "critical" ? "" : " (%)"
                }}<input
                  type="number"
                  [name]="g.key"
                  [(ngModel)]="limits[g.key]"
                  [min]="g.key === 'mandatory' ? 100 : 0"
                  [readOnly]="g.key === 'mandatory'"
                  [max]="g.key === 'critical' ? 1000 : 100"
                  [step]="g.key === 'critical' ? 1 : 0.1"
                  required
              /></label>
            }
            <div class="full-width">
              <button class="primary" [disabled]="busy()">
                Guardar criterios
              </button>
            </div>
          </form>
        </section>
      }
    }
  `,
})
export class Gates {
  api = inject(Api);
  busy = signal(false);
  limits: Record<string, number> = {};
  ngOnInit() {
    for (const g of this.api.snapshot()?.gates || [])
      this.limits[g.key] = g.expected;
  }
  passed() {
    return this.api.snapshot()?.gates.filter((g) => g.passed).length || 0;
  }
  async evaluate() {
    this.busy.set(true);
    try {
      const result = await this.api.post<ReturnType<typeof this.api.snapshot>>(
        `releases/${this.api.releaseId()}/evaluate`,
      );
      this.api.snapshot.set(result);
      this.api.success("Evaluación registrada en el historial de auditoría.");
    } catch (e) {
      this.api.message(e);
    } finally {
      this.busy.set(false);
    }
  }
  async save() {
    this.busy.set(true);
    try {
      const isRelease = !!this.api.releaseId();
      const resource = isRelease ? "releases" : "projects";
      const id = isRelease ? this.api.releaseId() : this.api.projectId();
      const current = await this.api.get<Entity>(`${resource}/${id}`);
      const body: Record<string, unknown> = {
        title: current.title,
        description: current["description"],
        owner: current["owner"],
        status: current["status"],
        target_date: current["target_date"],
        gates: this.limits,
      };
      if (isRelease) {
        body["version"] = current["version"];
        body["evidence"] = current["evidence"];
      }
      await this.api.put(`${resource}/${id}`, body);
      await this.api.refresh();
      this.api.success("Límites de calidad guardados.");
    } catch (e) {
      this.api.message(e);
    } finally {
      this.busy.set(false);
    }
  }
}
