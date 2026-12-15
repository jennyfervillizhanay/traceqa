import { Component, inject, signal } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { RouterLink } from "@angular/router";
import { Api } from "../core/api";
import { MatrixTable } from "../shared/matrix";
@Component({
  standalone: true,
  imports: [FormsModule, RouterLink, MatrixTable],
  template: `
    <section class="page-heading">
      <div class="accented">
        <h1>Trazabilidad</h1>
        <p>
          Del requisito a la entrega: consulta relaciones, cobertura e impacto.
        </p>
      </div>
      <div class="segmented">
        <button [class.active]="view() === 'table'" (click)="view.set('table')">
          Tabla</button
        ><button
          [class.active]="view() === 'graph'"
          (click)="view.set('graph')"
        >
          Relaciones
        </button>
      </div>
    </section>
    @if (api.snapshot(); as s) {
      <div class="stat-strip">
        <span
          ><strong>{{ s.metrics["coverage"] }} %</strong> de cobertura</span
        ><span
          ><strong>{{
            s.metrics["requirements"] - s.metrics["covered"]
          }}</strong>
          requisitos sin cobertura</span
        ><span
          ><strong>{{ s.orphan_tests.length }}</strong> pruebas sin
          requisito</span
        ><span
          ><strong>{{ s.metrics["traceability"] }} %</strong> de
          trazabilidad</span
        >
      </div>
      @if (view() === "table") {
        <t-matrix />
      } @else {
        <section class="panel">
          <div class="toolbar">
            <label
              >Requisito de origen<select [(ngModel)]="requirementId">
                @for (row of s.matrix; track row.id) {
                  <option [ngValue]="row.id">
                    {{ row.reference }} · {{ row.title }}
                  </option>
                }
              </select></label
            >
          </div>
          @for (row of s.matrix; track row.id) {
            @if (row.id === requirementId) {
              <h2>{{ row.title }}</h2>
              <p class="muted">
                Un cambio en este requisito afecta a {{ row.test_count }} casos
                y a la release REL-{{ row.release_id }}.
              </p>
              <div
                class="trace-graph"
                role="img"
                [attr.aria-label]="'Relaciones de ' + row.reference"
              >
                <div class="graph-column">
                  <h3>Requisito</h3>
                  <span class="graph-node selected">{{ row.reference }}</span>
                </div>
                <div class="graph-column">
                  <h3>Casos de prueba</h3>
                  @for (id of row.test_ids; track id) {
                    <a class="graph-node" routerLink="/pruebas">TC-{{ id }}</a>
                  } @empty {
                    <span class="graph-node missing">Sin cobertura</span>
                  }
                </div>
                <div class="graph-column">
                  <h3>Ejecuciones</h3>
                  @for (id of row.execution_ids; track id) {
                    <a class="graph-node" routerLink="/ejecuciones"
                      >EXE-{{ id }}</a
                    >
                  } @empty {
                    <span class="graph-node missing">Sin ejecución</span>
                  }
                </div>
                <div class="graph-column">
                  <h3>Defectos</h3>
                  @for (id of row.defect_ids; track id) {
                    <a class="graph-node danger" routerLink="/defectos"
                      >DEF-{{ id }}</a
                    >
                  } @empty {
                    <span class="muted">Sin defectos vinculados</span>
                  }
                </div>
                <div class="graph-column">
                  <h3>Release</h3>
                  <a class="graph-node" routerLink="/releases"
                    >REL-{{ row.release_id }}</a
                  >
                </div>
              </div>
              <p class="footnote">
                Las columnas siguen las relaciones persistidas. Selecciona un
                registro para abrir su módulo.
              </p>
            }
          }
        </section>
      }
    }
  `,
})
export class Traceability {
  api = inject(Api);
  view = signal("table");
  requirementId = this.api.snapshot()?.matrix[0]?.id || 0;
}
