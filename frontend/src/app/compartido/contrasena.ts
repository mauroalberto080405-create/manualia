import { Component, computed, input } from '@angular/core';
import { AbstractControl, ValidationErrors } from '@angular/forms';

/** Mismas reglas que el backend (esquemas.py): así el usuario ve el error antes de enviar. */
export const REGLAS_CONTRASENA = [
  { texto: 'Al menos 8 caracteres', cumple: (v: string) => v.length >= 8 },
  { texto: 'Una letra mayúscula', cumple: (v: string) => /[A-Z]/.test(v) },
  { texto: 'Un número', cumple: (v: string) => /\d/.test(v) },
];

export function contrasenaFuerte(control: AbstractControl<string>): ValidationErrors | null {
  const valor = control.value ?? '';
  const ok =
    REGLAS_CONTRASENA.every((r) => r.cumple(valor)) && new TextEncoder().encode(valor).length <= 72;
  return ok ? null : { contrasenaDebil: true };
}

@Component({
  selector: 'app-reglas-contrasena',
  template: `
    <ul class="reglas" aria-label="Requisitos de la contraseña">
      @for (regla of reglas(); track regla.texto) {
        <li [class.cumple]="regla.cumple">
          <span class="icono" aria-hidden="true">{{
            regla.cumple ? 'check_circle' : 'radio_button_unchecked'
          }}</span>
          {{ regla.texto }}
        </li>
      }
    </ul>
  `,
})
export class ReglasContrasena {
  readonly valor = input('');
  protected readonly reglas = computed(() =>
    REGLAS_CONTRASENA.map((r) => ({ texto: r.texto, cumple: r.cumple(this.valor()) })),
  );
}
