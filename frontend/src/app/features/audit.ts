import { LocalDate } from "../shared/local-date";
import { Component, inject, signal } from "@angular/core";
import { JsonPipe } from "@angular/common";
import { FormsModule } from "@angular/forms";
import { Api } from "../core/api";
import { Entity, ENTITY_LABELS } from "../core/types";
import { Badge } from "../shared/badge";
@Component({
  standalone: true,
  imports: [LocalDate, JsonPipe, FormsModule, Badge],
  template: `
    <section class="page-heading">
      <div class="accented">
        <h1>Registro de auditoría</h1>
        <p>
          Historial de operaciones del proyecto, disponible solo para consulta.
        </p>
      </div>
      <button (click)="load()">Actualizar</button>
    </section>
    <section class="panel">
      <div class="toolbar">
        <label
          >Entidad<select
            [(ngModel)]="entity"
            (ngModelChange)="page.set(1); load()"
          >
            <option value="">Todas las entidades</option>
            @for (e of entities; track e) {
              <option [value]="e">{{ entityLabels[e] || e }}</option>
            }
          </select></label
        ><span class="muted">{{ total() }} operaciones registradas</span>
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
              <th>Fecha</th>
              <th>Usuario</th>
              <th>Entidad</th>
              <th>Acción</th>
              <th>Resultado</th>
              <th>Cambios</th>
            </tr>
          </thead>
          <tbody>
            @for (row of rows(); track row.id) {
              <tr>
                <td class="nowrap">{{ row["timestamp"] | localDate: true }}</td>
                <td>{{ row["user"] }}</td>
                <td>
                  {{ entityLabels[row["entity"]] || row["entity"] }}
                  {{ row["entity_id"] ? "#" + row["entity_id"] : "" }}
                </td>
                <td>{{ row["action"] }}</td>
                <td><t-badge [text]="row['result']" /></td>
                <td>
                  <details>
                    <summary>Ver registro</summary>
                    <pre>{{ row["changes"] | json }}</pre>
                  </details>
                </td>
              </tr>
            } @empty {
              <tr>
                <td colspan="6" class="empty">
                  No hay operaciones para estos filtros.
                </td>
              </tr>
            }
          </tbody>
        </table>
      </div>
      <div class="pagination">
        <span>Página {{ page() }}</span>
        <div>
          <button
            [disabled]="page() === 1"
            (click)="page.set(page() - 1); load()"
          >
            Anterior</button
          ><button
            [disabled]="page() * 50 >= total()"
            (click)="page.set(page() + 1); load()"
          >
            Siguiente
          </button>
        </div>
      </div>
    </section>
  `,
})
export class Audit {
  readonly entityLabels = ENTITY_LABELS;
  api = inject(Api);
  rows = signal<Entity[]>([]);
  total = signal(0);
  page = signal(1);
  entity = "";
  entities = [
    "projects",
    "requirements",
    "tests",
    "executions",
    "defects",
    "releases",
    "activities",
    "imports",
    "reports",
  ];
  ngOnInit() {
    this.load();
  }
  async load() {
    try {
      const response = await this.api.get<{ items: Entity[]; total: number }>(
        "audit",
        {
          project_id: this.api.projectId(),
          page: this.page(),
          entity: this.entity,
        },
      );
      this.rows.set(response.items);
      this.total.set(response.total);
    } catch (e) {
      this.api.message(e);
    }
  }
}
