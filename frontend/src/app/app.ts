import { Login } from "./features/auth/login";
import { Component, effect, inject, signal } from "@angular/core";
import {
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
} from "@angular/router";
import { FormsModule } from "@angular/forms";
import { Api } from "./core/api";
import { Theme } from "./core/theme";
import { Icon } from "./shared/icon";
@Component({
  selector: "app-root",
  standalone: true,
  imports: [
    RouterOutlet,
    RouterLink,
    RouterLinkActive,
    FormsModule,
    Icon,
    Login,
  ],
  templateUrl: "./app.html",
})
export class App {
  api = inject(Api);
  theme = inject(Theme);
  router = inject(Router);
  ready = signal(false);
  menu = signal(false);
  notifications = signal(false);
  alerts = signal<any[]>([]);
  links = [
    ["", "Inicio", "house"],
    ["requisitos", "Requisitos", "file-text"],
    ["pruebas", "Pruebas", "flask-conical"],
    ["ejecuciones", "Ejecuciones", "play"],
    ["defectos", "Defectos", "bug"],
    ["trazabilidad", "Trazabilidad", "network"],
    ["releases", "Releases", "layers"],
    ["informes", "Informes", "chart-no-axes-combined"],
  ];
  initials() {
    return (
      (this.api.user()?.name[0] || "Q") + (this.api.user()?.surname[0] || "A")
    );
  }
  projectDemo() {
    return this.api.projects().find((p) => p.id === this.api.projectId())?.[
      "demo"
    ];
  }
  constructor() {
    effect(() => {
      if (!this.api.user()) {
        this.menu.set(false);
        this.notifications.set(false);
        this.alerts.set([]);
      }
    });
  }
  async ngOnInit() {
    if (await this.api.restore())
      this.theme.restore(this.api.user()?.preferences.theme || "system");
    this.ready.set(true);
  }
  async changeProject(value: string) {
    this.api.projectId.set(Number(value));
    try {
      await this.api.loadReleases();
      await this.reloadRoute();
    } catch (e) {
      this.api.message(e);
    }
  }
  async changeRelease(value: string) {
    this.api.releaseId.set(value ? Number(value) : null);
    try {
      await this.api.refresh();
      await this.reloadRoute();
    } catch (e) {
      this.api.message(e);
    }
  }
  async reloadRoute() {
    const url = this.router.url;
    await this.router.navigateByUrl("/__refresh", { skipLocationChange: true });
    await this.router.navigateByUrl(url);
  }
  toggleAccount() {
    this.notifications.set(false);
    this.menu.update((value) => !value);
  }
  async logout() {
    try {
      await this.api.logout();
      this.menu.set(false);
    } catch (e) {
      this.api.message(e);
    }
  }
  async showNotifications() {
    this.menu.set(false);
    this.notifications.set(!this.notifications());
    if (this.notifications()) {
      try {
        this.alerts.set(await this.api.get<any[]>("notifications"));
      } catch (e) {
        this.api.message(e);
      }
    }
  }
  async read(id: number) {
    try {
      await this.api.post(`notifications/${id}/read`);
      this.alerts.update((rows) =>
        rows.map((r) => (r.id === id ? { ...r, read: true } : r)),
      );
    } catch (e) {
      this.api.message(e);
    }
  }
  async appearance(value: string) {
    this.theme.set(value as "light" | "dark" | "system");
    const u = this.api.user();
    if (u) {
      try {
        const updated = await this.api.put<typeof u>("auth/preferences", {
          ...u.preferences,
          theme: value,
        });
        this.api.user.set(updated);
      } catch (e) {
        this.api.message(e);
      }
    }
  }
}
