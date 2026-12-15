import { Component, computed, input } from "@angular/core";
import { Entity } from "../core/types";
import { LocalDate } from "./local-date";
@Component({
  selector: "t-timeline",
  standalone: true,
  imports: [LocalDate],
  template: `<section class="panel timeline-panel">
    <div class="section-title">
      <h2>Cronograma de actividades</h2>
      <span class="muted"
        >{{ firstDate() | localDate }} — {{ lastDate() | localDate }}</span
      >
    </div>
    @for (row of items(); track row.id) {
      <div class="timeline-row">
        <div>
          <strong>{{ row.title }}</strong><small
            >{{ row["start_date"] | localDate }} —
            {{ row["target_date"] | localDate }}
            @if (row["dependency_id"]) {
              · Depende de ACT-{{ row["dependency_id"] }}
            }
          </small>
        </div>
        <div class="timeline-track">
          <div
            class="timeline-bar"
            [style.left.%]="position(row)"
            [style.width.%]="width(row)"
          >
            <div [style.width.%]="row['progress']"></div>
            <span>{{ row["progress"] }} %</span>
          </div>
        </div>
      </div>
    } @empty {
      <p class="empty">Añade actividades para visualizar el cronograma.</p>
    }
  </section>`,
})
export class Timeline {
  items = input<Entity[]>([]);
  firstDate = computed(
    () =>
      this.items()
        .map((r) => String(r["start_date"]))
        .filter(Boolean)
        .sort()[0],
  );
  lastDate = computed(() =>
    this.items()
      .map((r) => String(r["target_date"]))
      .filter(Boolean)
      .sort()
      .at(-1),
  );
  day(value: unknown) {
    return new Date(String(value) + "T12:00:00Z").getTime() / 86400000;
  }
  span() {
    return Math.max(
      1,
      this.day(this.lastDate()) - this.day(this.firstDate()) + 1,
    );
  }
  position(row: Entity) {
    return (
      ((this.day(row["start_date"]) - this.day(this.firstDate())) /
        this.span()) *
      100
    );
  }
  width(row: Entity) {
    return Math.max(
      1,
      ((this.day(row["target_date"]) - this.day(row["start_date"]) + 1) /
        this.span()) *
        100,
    );
  }
}
