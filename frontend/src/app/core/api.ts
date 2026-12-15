import { DestroyRef, Injectable, inject, signal } from "@angular/core";
import {
  HttpClient,
  HttpErrorResponse,
  HttpInterceptorFn,
  HttpParams,
} from "@angular/common/http";
import { catchError, firstValueFrom, map, throwError } from "rxjs";
import { Entity, Snapshot, User } from "./types";
class SessionChanged extends Error {}
interface SessionResponse {
  user: User;
  csrf: string;
  expires_at?: string;
}
export const csrfInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith("/api/")) return next(req);
  const api = inject(Api);
  const generation = api.generation;
  return next(
    req.clone({
      withCredentials: true,
      setHeaders: api.csrf ? { "X-CSRF-Token": api.csrf } : {},
    }),
  ).pipe(
    map((event) => {
      if (generation !== api.generation) throw new SessionChanged();
      return event;
    }),
    catchError((error: unknown) => {
      if (
        error instanceof HttpErrorResponse &&
        generation === api.generation &&
        !req.url.endsWith("/auth/login") &&
        (error.status === 401 ||
          (error.status === 403 &&
            error.error?.detail ===
              "La sesión de seguridad ha cambiado. Recarga la página."))
      ) {
        api.invalidate();
      }
      return throwError(() => error);
    }),
  );
};
@Injectable({ providedIn: "root" })
export class Api {
  private http = inject(HttpClient);
  user = signal<User | null>(null);
  projects = signal<Entity[]>([]);
  releases = signal<Entity[]>([]);
  projectId = signal(Number(localStorage.getItem("traceqa-project")) || 1);
  releaseId = signal<number | null>(null);
  snapshot = signal<Snapshot | null>(null);
  notice = signal("");
  error = signal("");
  loading = signal(false);
  generation = 0;
  csrf = "";
  private expiryTimer?: ReturnType<typeof setTimeout>;
  private validating = false;
  constructor() {
    const focus = () => {
      if (this.user()) void this.checkSession();
    };
    const visibility = () => {
      if (document.visibilityState === "visible") focus();
    };
    const storage = (event: StorageEvent) => {
      if (event.key === "traceqa-session-ended") this.invalidate(false);
    };
    window.addEventListener("focus", focus);
    window.addEventListener("pageshow", focus);
    document.addEventListener("visibilitychange", visibility);
    window.addEventListener("storage", storage);
    const interval = setInterval(focus, 30000);
    inject(DestroyRef).onDestroy(() => {
      clearInterval(interval);
      clearTimeout(this.expiryTimer);
      window.removeEventListener("focus", focus);
      window.removeEventListener("pageshow", focus);
      document.removeEventListener("visibilitychange", visibility);
      window.removeEventListener("storage", storage);
    });
  }
  invalidate(broadcast = true) {
    this.generation++;
    clearTimeout(this.expiryTimer);
    this.csrf = "";
    this.user.set(null);
    this.projects.set([]);
    this.releases.set([]);
    this.snapshot.set(null);
    this.projectId.set(0);
    this.releaseId.set(null);
    this.error.set("");
    this.notice.set("");
    this.loading.set(false);
    localStorage.removeItem("traceqa-project");
    if (broadcast)
      localStorage.setItem(
        "traceqa-session-ended",
        String(Date.now()) + Math.random(),
      );
  }
  private scheduleExpiry(value?: string) {
    clearTimeout(this.expiryTimer);
    if (value) {
      const remaining = Date.parse(value) - Date.now();
      if (!Number.isFinite(remaining) || remaining <= 0) {
        this.invalidate();
        throw new SessionChanged();
      }
      this.expiryTimer = setTimeout(
        () => this.invalidate(),
        Math.min(remaining, 2147483647),
      );
    }
  }
  async checkSession() {
    if (!this.user() || this.validating) return;
    this.validating = true;
    const generation = this.generation;
    try {
      const response = await this.get<SessionResponse>("auth/me");
      if (generation === this.generation)
        this.scheduleExpiry(response.expires_at);
    } catch (error) {
      this.message(error);
    } finally {
      this.validating = false;
    }
  }
  private current(generation: number) {
    if (generation !== this.generation) throw new SessionChanged();
  }
  get<T>(path: string, params: Record<string, unknown> = {}) {
    let p = new HttpParams();
    for (const [k, v] of Object.entries(params)) {
      if (v !== null && v !== undefined && v !== "") p = p.set(k, String(v));
    }
    return firstValueFrom(this.http.get<T>("/api/v1/" + path, { params: p }));
  }
  post<T>(
    path: string,
    body: unknown = {},
    params: Record<string, unknown> = {},
  ) {
    return firstValueFrom(
      this.http.post<T>("/api/v1/" + path, body, {
        params: params as Record<string, string | number | boolean>,
      }),
    );
  }
  put<T>(path: string, body: unknown) {
    return firstValueFrom(this.http.put<T>("/api/v1/" + path, body));
  }
  delete<T>(path: string) {
    return firstValueFrom(this.http.delete<T>("/api/v1/" + path));
  }
  async restore() {
    const generation = this.generation;
    try {
      const r = await this.get<SessionResponse>("auth/me");
      this.current(generation);
      this.csrf = r.csrf;
      this.scheduleExpiry(r.expires_at);
      await this.loadContext();
      this.current(generation);
      this.error.set("");
      this.user.set(r.user);
      return true;
    } catch {
      if (generation === this.generation) this.invalidate(false);
      return false;
    }
  }
  async login(email: string, password: string) {
    this.invalidate();
    const generation = this.generation;
    const r = await this.post<SessionResponse>("auth/login", {
      email,
      password,
    });
    this.current(generation);
    this.csrf = r.csrf;
    this.scheduleExpiry(r.expires_at);
    try {
      await this.loadContext();
      this.current(generation);
      this.error.set("");
      this.user.set(r.user);
    } catch (error) {
      if (generation === this.generation) this.invalidate();
      throw error;
    }
  }
  async logout() {
    try {
      await this.post("auth/logout");
    } finally {
      this.invalidate();
    }
  }
  async loadContext() {
    const generation = this.generation;
    const projects = await this.get<Entity[]>("projects");
    this.current(generation);
    this.projects.set(projects);
    if (!projects.some((p) => p.id === this.projectId()))
      this.projectId.set(projects[0]?.id || 0);
    await this.loadReleases();
  }
  async loadReleases() {
    if (!this.projectId()) {
      this.releases.set([]);
      this.snapshot.set(null);
      return;
    }
    localStorage.setItem("traceqa-project", String(this.projectId()));
    const generation = this.generation;
    const response = await this.get<{ items: Entity[] }>("releases", {
      project_id: this.projectId(),
      size: 200,
    });
    this.current(generation);
    this.releases.set(response.items);
    if (!response.items.some((r) => r.id === this.releaseId()))
      this.releaseId.set(response.items[0]?.id || null);
    await this.refresh();
  }
  async refresh() {
    if (!this.projectId()) return;
    const generation = this.generation;
    const data = await this.get<Snapshot>("dashboard", this.context());
    this.current(generation);
    this.snapshot.set(data);
  }
  context() {
    return { project_id: this.projectId(), release_id: this.releaseId() };
  }
  message(err: unknown) {
    if (
      err instanceof SessionChanged ||
      !this.user() ||
      (err instanceof HttpErrorResponse && err.status === 401)
    )
      return;
    this.error.set(
      err instanceof HttpErrorResponse
        ? typeof err.error?.detail === "string"
          ? err.error.detail
          : "No se ha podido completar la operación. Revisa los datos."
        : "No se ha podido conectar con TraceQA.",
    );
  }
  success(message: string) {
    this.notice.set(message);
    setTimeout(() => this.notice.set(""), 5000);
  }
  async download(
    report: string,
    format: string,
    filters: Record<string, string> = {},
  ) {
    const query = new URLSearchParams(
      Object.entries({ ...this.context(), ...filters })
        .filter(([, v]) => v !== null && String(v) !== "")
        .map(([k, v]) => [k, String(v)]),
    );
    const blob = await firstValueFrom(
      this.http.get(`/api/v1/reports/${report}.${format}?${query}`, {
        responseType: "blob",
      }),
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `traceqa-${report}.${format}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    this.success("Informe generado con los datos del alcance seleccionado.");
  }
}
