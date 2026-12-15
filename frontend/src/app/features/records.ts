import { ExecutionAnalysis } from "../shared/execution-analysis";
import { Timeline } from "../shared/timeline";
import { LocalDate } from "../shared/local-date";
import {
  Component,
  ElementRef,
  inject,
  signal,
  viewChild,
} from "@angular/core";
import { JsonPipe } from "@angular/common";
import { ActivatedRoute, RouterLink } from "@angular/router";
import { FormsModule } from "@angular/forms";
import { HttpErrorResponse } from "@angular/common/http";
import { Api } from "../core/api";
import { Entity, Page, Field } from "../core/types";
import { modules, ModuleConfig } from "../core/modules";
import { Icon } from "../shared/icon";
import { Badge } from "../shared/badge";
import { Editor } from "../shared/editor";
@Component({
  standalone: true,
  imports: [
    LocalDate,
    RouterLink,
    FormsModule,
    JsonPipe,
    Icon,
    Badge,
    Editor,
    Timeline,
    ExecutionAnalysis,
  ],
  templateUrl: "./records.html",
})
export class Records {
  api = inject(Api);
  route = inject(ActivatedRoute);
  config: ModuleConfig = modules["requisitos"];
  module = "";
  items = signal<Entity[]>([]);
  total = signal(0);
  page = signal(1);
  size = 20;
  query = "";
  state = "";
  area = "";
  sort = "id";
  direction = "asc";
  loading = signal(false);
  editing = signal<Entity | null>(null);
  selected = signal<Entity | null>(null);
  relations = signal<Record<string, Entity[]>>({});
  history = signal<Entity[]>([]);
  editor = viewChild.required(Editor);
  archiveDialog =
    viewChild.required<ElementRef<HTMLDialogElement>>("archiveDialog");
  archiveTarget = signal<Entity | null>(null);
  detailTab = signal("Detalle");
  readonly Math = Math;
  ngOnInit() {
    this.route.paramMap.subscribe((params) => {
      this.module = params.get("module") || "requisitos";
      this.config = modules[this.module];
      if (this.config) {
        this.page.set(1);
        this.query = "";
        this.state = "";
        this.area = "";
        this.detailVersion++;
        this.history.set([]);
        this.selected.set(null);
        this.load();
        this.loadRelations();
      }
    });
  }
  private loadVersion = 0;
  async load() {
    const version = ++this.loadVersion;
    if (!this.config) return;
    this.loading.set(true);
    try {
      const result =
        this.config.resource === "projects"
          ? { items: await this.api.get<Entity[]>("projects"), total: 0 }
          : await this.api.get<Page>(this.config.resource, {
              ...this.api.context(),
              q: this.query,
              status: this.state,
              area: this.area,
              page: this.page(),
              size: this.size,
              sort: this.sort,
              direction: this.direction,
            });
      if (version !== this.loadVersion) return;
      this.items.set(result.items);
      this.total.set(
        this.config.resource === "projects"
          ? result.items.length
          : result.total,
      );
    } catch (e) {
      this.api.message(e);
    } finally {
      if (version === this.loadVersion) this.loading.set(false);
    }
  }
  async loadRelations() {
    const version = this.loadVersion;
    const fields = this.config.fields;
    const projectId = this.api.projectId();
    try {
      const data: Record<string, Entity[]> = {};
      for (const field of fields) {
        if (field.relation && !data[field.relation]) {
          let rows: Entity[] = [];
          let page = 1;
          let total = 0;
          do {
            const result = await this.api.get<Page>(field.relation, {
              project_id: projectId,
              page,
              size: 200,
            });
            rows = rows.concat(result.items);
            total = result.total;
            page++;
          } while (rows.length < total);
          data[field.relation] = rows;
        }
      }
      if (version === this.loadVersion && projectId === this.api.projectId())
        this.relations.set(data);
    } catch (e) {
      this.api.message(e);
    }
  }
  newLabel() {
    return (
      (["ejecución", "actividad", "suite", "release"].includes(
        this.config.singular,
      )
        ? "Nueva "
        : "Nuevo ") + this.config.singular
    );
  }
  states() {
    return this.config.fields.find((f) => f.key === "status")?.options || [];
  }
  fields(): Field[] {
    return this.config.fields;
  }
  async open(row: Entity | null = null) {
    this.editing.set(row);
    try {
      const detail = row
        ? await this.api.get<Entity>(`${this.config.resource}/${row.id}`)
        : {};
      this.editor().open({ release_id: this.api.releaseId(), ...detail });
    } catch (e) {
      this.api.message(e);
    }
  }
  async save(value: Record<string, unknown>) {
    try {
      let body = { ...value };
      const existing = this.editing();
      if (existing && ["projects", "releases"].includes(this.config.resource)) {
        const old = await this.api.get<Entity>(
          `${this.config.resource}/${existing.id}`,
        );
        body = { ...body, gates: old["gates"] };
      }
      if (existing)
        await this.api.put(`${this.config.resource}/${existing.id}`, body);
      else
        await this.api.post(this.config.resource, body, {
          project_id: this.api.projectId(),
        });
      this.editor().close();
      this.api.success(existing ? "Registro actualizado." : "Registro creado.");
      if (this.config.resource === "projects") await this.api.loadContext();
      else if (this.config.resource === "releases")
        await this.api.loadReleases();
      else await this.api.refresh();
      await this.load();
      await this.loadRelations();
      if (this.selected() && existing?.id === this.selected()?.id)
        await this.show(existing!);
    } catch (e) {
      this.editor().failed(
        e instanceof HttpErrorResponse && typeof e.error?.detail === "string"
          ? e.error.detail
          : "No se ha podido guardar. Revisa los datos.",
      );
    }
  }
  private detailVersion = 0;
  async show(row: Entity) {
    const version = ++this.detailVersion;
    const resource = this.config.resource;
    this.selected.set(null);
    this.history.set([]);
    try {
      const detail = await this.api.get<Entity>(`${resource}/${row.id}`);
      if (version !== this.detailVersion || resource !== this.config.resource)
        return;
      this.selected.set(detail);
      this.detailTab.set("Detalle");
      const result = await this.api.get<{ items: Entity[] }>("audit", {
        project_id:
          this.config.resource === "projects" ? row.id : this.api.projectId(),
        entity: this.config.resource,
        entity_id: row.id,
      });
      if (version === this.detailVersion) this.history.set(result.items);
    } catch (e) {
      this.api.message(e);
    }
  }
  value(row: Entity, key: string) {
    const value = row[key];
    if (value === null || value === undefined || value === "") return "—";
    if (Array.isArray(value)) return value.map((v) => "REQ-" + v).join(", ");
    if (typeof value === "object") return JSON.stringify(value);
    return String(value);
  }
  requestArchive(row: Entity) {
    this.archiveTarget.set(row);
    this.archiveDialog().nativeElement.showModal();
  }
  cancelArchive() {
    this.archiveDialog().nativeElement.close();
    this.archiveTarget.set(null);
  }
  async archive() {
    const row = this.archiveTarget();
    if (!row) return;
    try {
      await this.api.post(`${this.config.resource}/${row.id}/archive`);
      this.cancelArchive();
      this.selected.set(null);
      if (this.config.resource === "projects") await this.api.loadContext();
      else await this.api.loadReleases();
      await this.load();
      this.api.success("Registro archivado. Su historial se conserva.");
    } catch (e) {
      this.api.message(e);
    }
  }
  filter() {
    this.page.set(1);
    this.load();
  }
  order(key: string) {
    if (this.sort === key)
      this.direction = this.direction === "asc" ? "desc" : "asc";
    else {
      this.sort = key;
      this.direction = "asc";
    }
    this.load();
  }
  pages() {
    return Math.max(1, Math.ceil(this.total() / this.size));
  }
  changePage(delta: number) {
    this.page.update((p) => p + delta);
    this.load();
  }
}
