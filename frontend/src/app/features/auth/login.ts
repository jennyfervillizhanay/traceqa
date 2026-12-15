import {
  Component,
  ElementRef,
  inject,
  signal,
  viewChild,
} from "@angular/core";
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from "@angular/forms";
import { HttpErrorResponse } from "@angular/common/http";
import { Api } from "../../core/api";
import { Theme } from "../../core/theme";
import { Icon } from "../../shared/icon";
@Component({
  selector: "t-login",
  standalone: true,
  imports: [ReactiveFormsModule, Icon],
  templateUrl: "./login.html",
  styleUrl: "./login.css",
})
export class Login {
  api = inject(Api);
  theme = inject(Theme);
  busy = signal(false);
  error = signal("");
  showPassword = signal(false);
  readonly year = new Date().getFullYear();
  emailInput = viewChild.required<ElementRef<HTMLInputElement>>("emailInput");
  passwordInput =
    viewChild.required<ElementRef<HTMLInputElement>>("passwordInput");
  form = new FormGroup({
    email: new FormControl("", {
      nonNullable: true,
      validators: [
        Validators.required,
        Validators.email,
        Validators.maxLength(254),
      ],
    }),
    password: new FormControl("", {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(128)],
    }),
  });
  invalid(field: "email" | "password") {
    const control = this.form.controls[field];
    return control.touched && control.invalid;
  }
  async submit(element?: HTMLFormElement) {
    if (this.busy()) return;
    // Read the browser's current values even when autofill emitted no input event.
    if (element) {
      const values = new FormData(element);
      this.form.setValue({
        email: String(values.get("email") ?? "").trim(),
        password: String(values.get("password") ?? ""),
      });
    }
    this.form.markAllAsTouched();
    this.error.set("");
    if (this.form.invalid) {
      (this.form.controls.email.invalid
        ? this.emailInput()
        : this.passwordInput()
      ).nativeElement.focus();
      return;
    }
    this.busy.set(true);
    this.api.error.set("");
    try {
      const { email, password } = this.form.getRawValue();
      await this.api.login(email.trim(), password);
      this.form.controls.password.reset();
      this.theme.set(
        this.api.user()!.preferences.theme || this.theme.selected(),
      );
    } catch (error) {
      const status = error instanceof HttpErrorResponse ? error.status : 0;
      this.error.set(
        status === 401
          ? "Correo o contraseña incorrectos."
          : status === 429
            ? "Demasiados intentos de acceso. Espera 15 minutos antes de volver a intentarlo."
            : status === 422
              ? "Revisa el correo y la contraseña."
              : "No se ha podido iniciar sesión. Inténtalo de nuevo en unos instantes.",
      );
    } finally {
      this.busy.set(false);
    }
  }
}
