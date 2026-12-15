import { Component, computed, inject, input, signal } from "@angular/core";
import { LocalDate } from "./local-date";
import { FormsModule } from "@angular/forms";
import { Api } from "../core/api";
import { Entity, Matrix } from "../core/types";
import { Badge } from "./badge";
import { Icon } from "./icon";
@Component({
  selector: "t-matrix",
  standalone: true,
  imports: [FormsModule, Badge, Icon, LocalDate],
  templateUrl: "./matrix.html",
})
export class MatrixTable {
  api = inject(Api);
  compact = input(false);
  search = signal("");
  area = signal("");
  coverage = signal("");
  state = signal("");
  page = signal(1);
  selected = signal<Matrix | null>(null);
  detail = signal<Entity | null>(null);
  tab = signal("Detalle");
  sort = signal("id");
  descending = signal(false);
  history = signal<Entity[]>([]);
  rows = computed(() => {
    let rows = (this.api.snapshot()?.matrix || []).filter(
      (r) =>
        (r.reference + " " + r.title)
          .toLowerCase()
          .includes(this.search().toLowerCase()) &&
        (!this.area() || r.area === this.area()) &&
        (!this.coverage() || r.covered === (this.coverage() === "covered")) &&
        (!this.state() || r.status === this.state()),
    );
    rows = [...rows].sort((a, b) => {
      const x = this.sort() === "title" ? a.title : a.id;
      const y = this.sort() === "title" ? b.title : b.id;
      return (x < y ? -1 : x > y ? 1 : 0) * (this.descending() ? -1 : 1);
    });
    return rows;
  });
  areas = computed(() => [
    ...new Set((this.api.snapshot()?.matrix || []).map((r) => r.area)),
  ]);
  visible = computed(() =>
    this.rows().slice(
      (this.page() - 1) * (this.compact() ? 5 : 15),
      this.page() * (this.compact() ? 5 : 15),
    ),
  );
  pages = computed(() =>
    Math.max(1, Math.ceil(this.rows().length / (this.compact() ? 5 : 15))),
  );
  ngOnInit() {
    const rows = this.api.snapshot()?.matrix || [];
    if (rows.length) this.select(rows.find((r) => r.id === 5) || rows[0]);
  }
  private selectionVersion = 0;
  async select(row: Matrix) {
    const version = ++this.selectionVersion;
    this.detail.set(null);
    this.history.set([]);
    this.selected.set(row);
    this.tab.set("Detalle");
    try {
      const detail = await this.api.get<Entity>(`requirements/${row.id}`);
      if (version !== this.selectionVersion) return;
      this.detail.set(detail);
      const history = await this.api.get<{ items: Entity[] }>("audit", {
        project_id: this.api.projectId(),
        entity: "requirements",
        entity_id: row.id,
      });
      if (version === this.selectionVersion) this.history.set(history.items);
    } catch (e) {
      this.api.message(e);
    }
  }
  toggleSort(value: string) {
    if (this.sort() === value) this.descending.set(!this.descending());
    else {
      this.sort.set(value);
      this.descending.set(false);
    }
  }
  criteria() {
    return String(this.detail()?.["acceptance"] || "")
      .split("\n")
      .filter(Boolean);
  }
  rangeEnd() {
    return Math.min(
      this.page() * (this.compact() ? 5 : 15),
      this.rows().length,
    );
  }
  filters() {
    this.page.set(1);
  }
}
