import { LocalDate } from "../shared/local-date";
import { Component, inject, signal, viewChild } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { RouterLink } from "@angular/router";
import { Api } from "../core/api";
import { Theme } from "../core/theme";
import { User, Preferences, Field, ROLE_LABELS } from "../core/types";
import { Editor } from "../shared/editor";
import { Badge } from "../shared/badge";
@Component({
  standalone: true,
  imports: [LocalDate, FormsModule, RouterLink, Editor, Badge],
  templateUrl: "./settings.html",
})
export class Settings {
  readonly roleLabels = ROLE_LABELS;
  api = inject(Api);
  theme = inject(Theme);
  tab = signal("Perfil");
  busy = signal(false);
  user!: User;
  preferences!: Preferences;
  currentPassword = "";
  newPassword = "";
  sessions = signal<any[]>([]);
  users = signal<User[]>([]);
  editor = viewChild.required(Editor);
  categories = [
    "Perfil",
    "General",
    "Apariencia",
    "Usuarios y permisos",
    "Proyectos",
    "Quality Gates",
    "Notificaciones",
    "Integraciones",
    "Seguridad",
    "Exportaciones",
  ];
  userFields: Field[] = [
    { key: "name", label: "Nombre", required: true },
    {
      key: "email",
      label: "Correo electrónico",
      type: "email",
      required: true,
    },
    {
      key: "password",
      label: "Contraseña inicial (mínimo 12 caracteres)",
      type: "password",
      required: true,
    },
    {
      key: "role",
      label: "Rol",
      type: "select",
      options: ["viewer", "analyst", "admin"],
      default: "viewer",
    },
    {
      key: "project_ids",
      label: "Proyectos permitidos",
      type: "select",
      relation: "projects",
      multiple: true,
    },
  ];
  ngOnInit() {
    this.user = structuredClone(this.api.user()!);
    this.preferences = Object.assign(
      {
        theme: "system",
        language: "es-ES",
        timezone: "Europe/Madrid",
        date_format: "DD/MM/YYYY",
        notifications: true,
      },
      this.user.preferences,
    );
    this.loadSessions();
    if (this.api.user()?.role === "admin") this.loadUsers();
  }
  async loadUsers() {
    try {
      this.users.set(await this.api.get<User[]>("users"));
    } catch (e) {
      this.api.message(e);
    }
  }
  async loadSessions() {
    try {
      this.sessions.set(await this.api.get<any[]>("auth/sessions"));
    } catch (e) {
      this.api.message(e);
    }
  }
  relations() {
    return { projects: this.api.projects() };
  }
  async save() {
    this.busy.set(true);
    try {
      const updated = await this.api.put<User>("auth/profile", {
        name: this.user.name,
        surname: this.user.surname,
        email: this.user.email,
        preferences: this.preferences,
      });
      this.api.user.set(updated);
      this.theme.set(this.preferences.theme);
      this.api.success("Perfil y preferencias guardados.");
    } catch (e) {
      this.api.message(e);
    } finally {
      this.busy.set(false);
    }
  }
  async setTheme() {
    this.theme.set(this.preferences.theme);
    await this.save();
  }
  async changePassword() {
    if (this.newPassword.length < 12) {
      this.api.error.set(
        "La nueva contraseña debe contener al menos 12 caracteres.",
      );
      return;
    }
    this.busy.set(true);
    try {
      await this.api.post("auth/password", {
        current_password: this.currentPassword,
        password: this.newPassword,
      });
      this.currentPassword = "";
      this.newPassword = "";
      await this.loadSessions();
      this.api.success(
        "Contraseña cambiada. Las demás sesiones han sido revocadas.",
      );
    } catch (e) {
      this.api.message(e);
    } finally {
      this.busy.set(false);
    }
  }
  async revoke(id: string) {
    try {
      await this.api.delete(`auth/sessions/${id}`);
      await this.loadSessions();
      this.api.success("Sesión revocada.");
    } catch (e) {
      this.api.message(e);
    }
  }
  async createUser(body: Record<string, unknown>) {
    try {
      await this.api.post("users", body);
      this.editor().close();
      await this.loadUsers();
      this.api.success("Usuario creado con los permisos seleccionados.");
    } catch {
      this.editor().failed(
        "No se ha podido crear el usuario. Revisa el correo y la contraseña (mínimo 12 caracteres).",
      );
    }
  }
}
