import { Pipe, PipeTransform, inject } from "@angular/core";
import { Api } from "../core/api";
@Pipe({ name: "localDate", standalone: true, pure: false })
export class LocalDate implements PipeTransform {
  private api = inject(Api);
  transform(value: unknown, withTime = false): string {
    if (!value) return "—";
    const text = String(value);
    const date = new Date(
      /^\d{4}-\d{2}-\d{2}$/.test(text) ? text + "T12:00:00Z" : text,
    );
    if (Number.isNaN(date.getTime())) return "—";
    const preferences = this.api.user()?.preferences;
    const parts = new Intl.DateTimeFormat("es-ES", {
      timeZone: preferences?.timezone || "Europe/Madrid",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      ...(withTime
        ? { hour: "2-digit", minute: "2-digit", hour12: false }
        : {}),
    }).formatToParts(date);
    const get = (type: string) =>
      parts.find((p) => p.type === type)?.value || "";
    const result =
      preferences?.date_format === "YYYY-MM-DD"
        ? `${get("year")}-${get("month")}-${get("day")}`
        : `${get("day")}/${get("month")}/${get("year")}`;
    return withTime ? result + ` ${get("hour")}:${get("minute")}` : result;
  }
}
