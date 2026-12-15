import { Injectable, signal } from "@angular/core";
type Appearance = "light" | "dark" | "system";
function storedAppearance(): Appearance | null {
  const value = localStorage.getItem("traceqa-theme");
  return value === "light" || value === "dark" || value === "system"
    ? value
    : null;
}
@Injectable({ providedIn: "root" })
export class Theme {
  selected = signal<Appearance>(storedAppearance() || "system");
  restore(accountAppearance: Appearance) {
    // A just-selected browser preference must not be overwritten by a stale server read.
    this.set(storedAppearance() || accountAppearance);
  }
  private media = matchMedia("(prefers-color-scheme: dark)");
  constructor() {
    this.media.addEventListener("change", () => this.apply());
    this.apply();
  }
  set(value: "light" | "dark" | "system") {
    this.selected.set(value);
    localStorage.setItem("traceqa-theme", value);
    this.apply();
  }
  apply() {
    document.documentElement.dataset["theme"] =
      this.selected() === "system"
        ? this.media.matches
          ? "dark"
          : "light"
        : this.selected();
  }
}
