import {
  Component,
  ChangeDetectorRef,
  inject,
  effect,
  untracked,
  ElementRef,
  input,
  output,
  signal,
  viewChild,
} from "@angular/core";
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from "@angular/forms";
import { Entity, Field, ROLE_LABELS } from "../core/types";
import { Icon } from "./icon";
@Component({
  selector: "t-editor",
  standalone: true,
  imports: [ReactiveFormsModule, Icon],
  templateUrl: "./editor.html",
})
export class Editor {
  readonly roleLabels = ROLE_LABELS;
  private changeDetector = inject(ChangeDetectorRef);
  title = input("Nuevo registro");
  fields = input<Field[]>([]);
  relations = input<Record<string, Entity[]>>({});
  saved = output<Record<string, unknown>>();
  dialog = viewChild.required<ElementRef<HTMLDialogElement>>("dialog");
  form = signal(new FormGroup<Record<string, FormControl>>({}));
  constructor() {
    effect(() => {
      const fields = this.fields();
      untracked(() => this.form.set(this.makeForm({}, fields)));
    });
  }
  busy = signal(false);
  error = signal("");
  private makeForm(data: Record<string, unknown>, fields: Field[]) {
    const controls: Record<string, FormControl> = {};
    for (const field of fields) {
      const value =
        data[field.key] ??
        field.default ??
        (field.multiple
          ? []
          : field.type === "checkbox"
            ? false
            : field.type === "number"
              ? 0
              : field.type === "select" && field.relation
                ? null
                : "");
      controls[field.key] = new FormControl(
        value,
        field.required
          ? [
              Validators.required,
              ...(field.key === "title" ? [Validators.minLength(3)] : []),
            ]
          : [],
      );
    }
    return new FormGroup(controls);
  }
  open(data: Record<string, unknown> = {}) {
    this.error.set("");
    this.busy.set(false);
    this.form.set(this.makeForm(data, this.fields()));
    this.changeDetector.detectChanges();
    this.dialog().nativeElement.showModal();
  }
  close() {
    this.dialog().nativeElement.close();
  }
  submit() {
    this.form().markAllAsTouched();
    if (this.form().invalid) return;
    this.busy.set(true);
    this.error.set("");
    this.saved.emit(this.form().getRawValue());
  }
  failed(message: string) {
    this.busy.set(false);
    this.error.set(message);
  }
}
