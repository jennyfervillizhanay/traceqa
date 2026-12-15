import { TestBed } from "@angular/core/testing";
import { provideHttpClient, withInterceptors } from "@angular/common/http";
import {
  HttpTestingController,
  provideHttpClientTesting,
} from "@angular/common/http/testing";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Api, csrfInterceptor } from "./api";
describe("API y contexto", () => {
  let api: Api;
  let http: HttpTestingController;
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([csrfInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    api = TestBed.inject(Api);
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => {
    http.verify();
    TestBed.resetTestingModule();
  });
  it("incluye únicamente filtros con valor", async () => {
    const request = api.get("requirements", {
      project_id: 7,
      release_id: null,
      q: "",
    });
    const r = http.expectOne("/api/v1/requirements?project_id=7");
    expect(r.request.withCredentials).toBe(true);
    r.flush({ items: [] });
    await request;
  });
  it("restaura usuario y sesión", async () => {
    const promise = api.restore();
    http
      .expectOne("/api/v1/auth/me")
      .flush({ user: { id: 3, name: "Ana" }, csrf: "csrf-test" });
    await Promise.resolve();
    http.expectOne("/api/v1/projects").flush([]);
    expect(await promise).toBe(true);
    expect(api.user()?.id).toBe(3);
  });
  it("presenta error de acceso sin sesión", async () => {
    const promise = api.restore();
    http
      .expectOne("/api/v1/auth/me")
      .flush(
        { detail: "Inicia sesión" },
        { status: 401, statusText: "Unauthorized" },
      );
    expect(await promise).toBe(false);
  });
  it("conserva el contexto de proyecto del navegador", () => {
    localStorage.setItem("traceqa-project", "9");
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    expect(TestBed.inject(Api).projectId()).toBe(9);
  });
  it("retira usuario, cachés y contexto al recibir un 401", async () => {
    api.user.set({ id: 3 } as any);
    api.projects.set([{ id: 1, title: "Privado" }]);
    api.releases.set([{ id: 1, title: "Privada" }]);
    api.snapshot.set({ metrics: { planned: 5 } } as any);
    api.csrf = "old";
    api.error.set("Error anterior");
    const request = api.get("requirements");
    const rejected = expect(request).rejects.toMatchObject({ status: 401 });
    http
      .expectOne("/api/v1/requirements")
      .flush(
        { detail: "Inicia sesión para continuar." },
        { status: 401, statusText: "Unauthorized" },
      );
    await rejected;
    expect(api.user()).toBeNull();
    expect(api.snapshot()).toBeNull();
    expect(api.projects()).toEqual([]);
    expect(api.releases()).toEqual([]);
    expect(api.csrf).toBe("");
    expect(api.error()).toBe("");
  });
  it("una respuesta pendiente no recupera datos tras invalidar", async () => {
    const pending = api.refresh();
    const rejected = expect(pending).rejects.toBeInstanceOf(Error);
    const request = http.expectOne("/api/v1/dashboard?project_id=1");
    api.invalidate();
    request.flush({ metrics: { planned: 99 } });
    await rejected;
    expect(api.snapshot()).toBeNull();
  });
  it("un 401 de una sesión anterior no borra el usuario nuevo", async () => {
    const pending = api.get("requirements");
    const rejected = expect(pending).rejects.toMatchObject({ status: 401 });
    const request = http.expectOne("/api/v1/requirements");
    api.invalidate(false);
    api.user.set({ id: 7 } as any);
    request.flush({}, { status: 401, statusText: "Unauthorized" });
    await rejected;
    expect(api.user()?.id).toBe(7);
  });
  it("retira la sesión al alcanzar la caducidad informada por el servidor", async () => {
    vi.useFakeTimers();
    try {
      const promise = api.restore();
      http.expectOne("/api/v1/auth/me").flush({
        user: { id: 3 },
        csrf: "test",
        expires_at: new Date(Date.now() + 1000).toISOString(),
      });
      await Promise.resolve();
      expect(api.user()).toBeNull();
      http.expectOne("/api/v1/projects").flush([]);
      await promise;
      expect(api.user()?.id).toBe(3);
      await vi.advanceTimersByTimeAsync(1001);
      expect(api.user()).toBeNull();
    } finally {
      vi.useRealTimers();
    }
  });
  it("el cierre de otra pestaña limpia la vista protegida", () => {
    api.user.set({ id: 3 } as any);
    window.dispatchEvent(
      new StorageEvent("storage", {
        key: "traceqa-session-ended",
        newValue: "changed",
      }),
    );
    expect(api.user()).toBeNull();
  });
});
