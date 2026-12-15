import { beforeEach, describe, expect, it, vi } from "vitest";
import { Theme } from "./theme";
describe("Preferencias de apariencia", () => {
  let dark = false;
  let changed: () => void = () => {};
  beforeEach(() => {
    localStorage.clear();
    dark = false;
    vi.stubGlobal("matchMedia", () => ({
      get matches() {
        return dark;
      },
      addEventListener: (_event: string, callback: () => void) => {
        changed = callback;
      },
    }));
  });
  it("aplica el tema guardado antes de navegar", () => {
    localStorage.setItem("traceqa-theme", "dark");
    new Theme();
    expect(document.documentElement.dataset["theme"]).toBe("dark");
  });
  it("guarda la selección", () => {
    const theme = new Theme();
    theme.set("dark");
    expect(localStorage.getItem("traceqa-theme")).toBe("dark");
    theme.set("light");
    expect(document.documentElement.dataset["theme"]).toBe("light");
  });
  it("reacciona a cambios del sistema", () => {
    const theme = new Theme();
    theme.set("system");
    dark = true;
    changed();
    expect(document.documentElement.dataset["theme"]).toBe("dark");
    dark = false;
    changed();
    expect(document.documentElement.dataset["theme"]).toBe("light");
  });
  it("conserva una selección local ante una respuesta anterior del servidor", () => {
    localStorage.setItem("traceqa-theme", "dark");
    const theme = new Theme();
    theme.restore("light");
    expect(theme.selected()).toBe("dark");
    expect(document.documentElement.dataset["theme"]).toBe("dark");
  });
  it("usa la preferencia de cuenta si el navegador no tiene una selección", () => {
    const theme = new Theme();
    theme.restore("dark");
    expect(theme.selected()).toBe("dark");
  });
  it("ignora valores de apariencia inválidos almacenados", () => {
    localStorage.setItem("traceqa-theme", "invalid");
    const theme = new Theme();
    theme.restore("dark");
    expect(theme.selected()).toBe("dark");
  });
});
