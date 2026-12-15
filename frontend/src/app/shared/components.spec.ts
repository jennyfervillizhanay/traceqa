import { TestBed } from "@angular/core/testing";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Badge } from "./badge";
import { Editor } from "./editor";
import { LocalDate } from "./local-date";
import { Api } from "../core/api";
describe("Componentes de calidad", () => {
  afterEach(() => TestBed.resetTestingModule());
  it("muestra estados con texto y semántica visual", () => {
    const fixture = TestBed.createComponent(Badge);
    fixture.componentRef.setInput("text", "Crítica");
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain("Crítica");
    expect(fixture.nativeElement.querySelector(".danger")).not.toBeNull();
  });
  it("valida campos requeridos del formulario antes de emitir", () => {
    const fixture = TestBed.createComponent(Editor);
    fixture.componentRef.setInput("fields", [
      { key: "title", label: "Título", required: true },
    ]);
    fixture.detectChanges();
    const dialog = fixture.nativeElement.querySelector("dialog");
    dialog.showModal = vi.fn();
    const editor = fixture.componentInstance;
    const saved = vi.fn();
    editor.saved.subscribe(saved);
    editor.open();
    editor.submit();
    expect(saved).not.toHaveBeenCalled();
    editor.form().controls["title"].setValue("Requisito de prueba");
    fixture.detectChanges();
    editor.submit();
    expect(saved).toHaveBeenCalledWith({ title: "Requisito de prueba" });
  });
  it("aplica formato y zona horaria del perfil", () => {
    TestBed.configureTestingModule({
      providers: [
        {
          provide: Api,
          useValue: {
            user: () => ({
              preferences: {
                date_format: "YYYY-MM-DD",
                timezone: "Europe/Madrid",
              },
            }),
          },
        },
      ],
    });
    const pipe = TestBed.runInInjectionContext(() => new LocalDate());
    expect(pipe.transform("2026-12-11T00:00:00Z", true)).toBe(
      "2026-12-11 01:00",
    );
  });
});
