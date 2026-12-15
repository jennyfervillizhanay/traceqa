import { Component, input } from "@angular/core";
@Component({
  selector: "t-badge",
  standalone: true,
  template: '<span class="badge" [class]="tone()">{{text()}}</span>',
})
export class Badge {
  text = input("");
  tone() {
    const v = this.text();
    return /Crítica|Fallida|No cumple|Bloqueada|Rechazado/.test(v)
      ? "danger"
      : /Aprob|Cubierto|Cumple|Entregada|Cerrado|Completado/.test(v)
        ? "success"
        : /Alta|Pendiente|Sin cobertura/.test(v)
          ? "warning"
          : "neutral";
  }
}
