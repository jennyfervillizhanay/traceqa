import { TestBed } from "@angular/core/testing";
import { signal } from "@angular/core";
import { HttpErrorResponse } from "@angular/common/http";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Login } from "./login";
import { Api } from "../../core/api";
import { Theme } from "../../core/theme";
describe("Autenticación simplificada", () => {
  let api: {
    login: ReturnType<typeof vi.fn>;
    user: ReturnType<typeof signal>;
    error: ReturnType<typeof signal>;
    success: ReturnType<typeof vi.fn>;
  };
  beforeEach(() => {
    localStorage.clear();
    vi.stubGlobal("matchMedia", () => ({
      matches: false,
      addEventListener: vi.fn(),
    }));
    api = {
      login: vi.fn(),
      user: signal(null),
      error: signal(""),
      success: vi.fn(),
    };
    TestBed.configureTestingModule({
      providers: [{ provide: Api, useValue: api }, Theme],
    });
  });
  afterEach(() => {
    TestBed.resetTestingModule();
    vi.unstubAllGlobals();
  });
  it("no precarga el correo ni información de credenciales", () => {
    const f = TestBed.createComponent(Login);
    f.detectChanges();
    expect(f.componentInstance.form.controls.email.value).toBe("");
    expect(f.nativeElement.textContent).not.toContain(".local-credentials");
  });
  it("impide enviar un formulario inválido", async () => {
    const f = TestBed.createComponent(Login);
    f.detectChanges();
    await f.componentInstance.submit();
    expect(api.login).not.toHaveBeenCalled();
    expect(f.componentInstance.form.controls.email.touched).toBe(true);
  });
  it("mantiene el valor al mostrar u ocultar la contraseña", () => {
    const f = TestBed.createComponent(Login);
    f.detectChanges();
    f.componentInstance.form.controls.password.setValue(
      "Dato ficticio de prueba",
    );
    f.componentInstance.showPassword.set(true);
    f.detectChanges();
    expect(f.nativeElement.querySelector("#auth-password").type).toBe("text");
    expect(f.componentInstance.form.controls.password.value).toBe(
      "Dato ficticio de prueba",
    );
  });
  it("oculta detalles internos de errores de acceso", async () => {
    const f = TestBed.createComponent(Login);
    f.detectChanges();
    f.componentInstance.form.setValue({
      email: "persona@example.com",
      password: "Dato ficticio de prueba",
    });
    api.login.mockRejectedValue(
      new HttpErrorResponse({
        status: 401,
        error: { detail: "Mensaje interno" },
      }),
    );
    await f.componentInstance.submit();
    expect(f.componentInstance.error()).toBe(
      "Correo o contraseña incorrectos.",
    );
    expect(f.componentInstance.busy()).toBe(false);
  });
  it("no permite dos envíos mientras espera una respuesta", async () => {
    const f = TestBed.createComponent(Login);
    f.detectChanges();
    f.componentInstance.form.setValue({
      email: "persona@example.com",
      password: "Dato ficticio de prueba",
    });
    let reject: (error: Error) => void = () => {};
    api.login.mockImplementation(
      () =>
        new Promise((_, no) => {
          reject = no;
        }),
    );
    const first = f.componentInstance.submit();
    await f.componentInstance.submit();
    expect(api.login).toHaveBeenCalledTimes(1);
    reject(new Error("offline"));
    await first;
  });
  it("sincroniza los valores autocompletados antes de validarlos", async () => {
    const f = TestBed.createComponent(Login);
    f.detectChanges();
    const form: HTMLFormElement = f.nativeElement.querySelector("form");
    const email: HTMLInputElement = form.querySelector("#auth-email")!;
    const password: HTMLInputElement = form.querySelector("#auth-password")!;
    email.value = "persona@example.com";
    password.value = "Dato ficticio de prueba";
    api.login.mockRejectedValue(new HttpErrorResponse({ status: 401 }));
    await f.componentInstance.submit(form);
    expect(api.login).toHaveBeenCalledWith(email.value, password.value);
    expect(f.componentInstance.form.valid).toBe(true);
  });
});
