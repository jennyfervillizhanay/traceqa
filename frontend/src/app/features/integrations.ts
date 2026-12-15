import { Component, inject, signal } from "@angular/core";
import { Api } from "../core/api";
import { Icon } from "../shared/icon";
@Component({
  standalone: true,
  imports: [Icon],
  template: `
    <section class="page-heading">
      <div class="accented">
        <h1>Integraciones CI/CD</h1>
        <p>Incorpora resultados de pruebas de forma validada y trazable.</p>
      </div>
      <span class="badge neutral">Sin conexión externa configurada</span>
    </section>
    <div class="two-columns">
      <section class="panel settings-panel">
        <h2><t-icon name="file-up" />Importar resultados</h2>
        <p>
          Admite JUnit XML y JSON. El lote completo se valida antes de guardar
          resultados. El límite es de 2 MB y 1.000 resultados.
        </p>
        <p class="muted">
          Cada caso debe existir en este proyecto. En JUnit usa
          <code>name="TC-123"</code>. La importación se aplicará a la release
          seleccionada.
        </p>
        <label class="upload-box"
          >Archivo de resultados<input
            type="file"
            accept=".xml,.json,application/json,application/xml,text/xml"
            (change)="pick($event)"
            [disabled]="busy() || api.user()?.role === 'viewer'"
        /></label>
        @if (file()) {
          <p>{{ file()!.name }} ({{ file()!.size }} bytes)</p>
        }
        <button
          class="primary"
          [disabled]="
            !file() ||
            !api.releaseId() ||
            busy() ||
            api.user()?.role === 'viewer'
          "
          (click)="upload()"
        >
          {{ busy() ? "Validando…" : "Validar e importar" }}
        </button>
        @if (result()) {
          <p role="status" class="success-inline">{{ result() }}</p>
        }
      </section>
      <section class="panel settings-panel">
        <h2><t-icon name="git-branch" />GitHub Actions</h2>
        <p>
          El repositorio incluye un pipeline de comprobaciones y un ejemplo de
          envío a la API. Su configuración está preparada; no se ha conectado
          ninguna cuenta ni ejecutado un workflow remoto.
        </p>
        <h3>Formato JSON</h3>
        <pre>{{ example }}</pre>
        <p class="muted">
          La automatización necesita acceso de red a una instalación propia y
          una sesión autorizada. No introduzcas tokens de GitHub en esta
          aplicación.
        </p>
      </section>
    </div>
  `,
})
export class Integrations {
  api = inject(Api);
  file = signal<File | null>(null);
  busy = signal(false);
  result = signal("");
  example = JSON.stringify(
    {
      release_id: 1,
      results: [
        {
          test_case_id: 1,
          status: "Aprobada",
          duration: 1.2,
          actual: "Respuesta esperada",
        },
      ],
    },
    null,
    2,
  );
  pick(event: Event) {
    this.file.set((event.target as HTMLInputElement).files?.[0] || null);
    this.result.set("");
  }
  async upload() {
    const file = this.file();
    if (!file) return;
    if (file.size > 2_000_000) {
      this.api.error.set("El archivo supera el límite de 2 MB.");
      return;
    }
    this.busy.set(true);
    try {
      const response = await this.api.post<{ imported: number }>(
        `imports/results?release_id=${this.api.releaseId()}`,
        file,
      );
      this.result.set(
        `${response.imported} resultados importados. No implica una conexión externa.`,
      );
      await this.api.refresh();
    } catch (e) {
      this.api.message(e);
    } finally {
      this.busy.set(false);
    }
  }
}
