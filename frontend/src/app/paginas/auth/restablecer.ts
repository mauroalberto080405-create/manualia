import { Component, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import {
  AbstractControl,
  NonNullableFormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  Validators,
} from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { BotonTema } from '../../compartido/boton-tema';
import { ReglasContrasena, contrasenaFuerte } from '../../compartido/contrasena';
import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';

function coinciden(grupo: AbstractControl): ValidationErrors | null {
  const { contrasena, confirmar } = grupo.value as { contrasena: string; confirmar: string };
  return contrasena === confirmar ? null : { noCoinciden: true };
}

@Component({
  selector: 'app-restablecer',
  imports: [ReactiveFormsModule, RouterLink, ReglasContrasena, BotonTema],
  template: `
    <main class="auth">
      <div class="auth-tema"><app-boton-tema /></div>
      <section class="auth-tarjeta">
        <a routerLink="/" class="marca"><span class="marca-logo">M</span> ManualIA</a>

        @if (listo()) {
          <div class="estado-final">
            <span class="icono icono-grande exito" aria-hidden="true">lock_reset</span>
            <h1>Contraseña actualizada</h1>
            <p>{{ listo() }}</p>
            <a routerLink="/login" class="btn btn-primario btn-bloque">Iniciar sesión</a>
          </div>
        } @else if (!token) {
          <div class="estado-final">
            <span class="icono icono-grande peligro" aria-hidden="true">link_off</span>
            <h1>Enlace incompleto</h1>
            <p>Ábrelo de nuevo desde el correo o pide uno nuevo.</p>
            <a routerLink="/olvide" class="btn btn-secundario btn-bloque">Pedir otro enlace</a>
          </div>
        } @else {
          <h1>Elige una nueva contraseña</h1>
          <p class="texto-suave">
            Por seguridad, se cerrarán tus sesiones abiertas en otros dispositivos.
          </p>

          <form [formGroup]="form" (ngSubmit)="guardar()" novalidate>
            <label class="campo">
              <span>Nueva contraseña</span>
              <input type="password" formControlName="contrasena" autocomplete="new-password" />
              <app-reglas-contrasena [valor]="contrasena()" />
            </label>

            <label class="campo">
              <span>Repite la contraseña</span>
              <input type="password" formControlName="confirmar" autocomplete="new-password" />
              @if (form.controls.confirmar.touched && form.hasError('noCoinciden')) {
                <small class="campo-error">Las contraseñas no coinciden.</small>
              }
            </label>

            @if (error()) {
              <p class="alerta alerta-error" role="alert">{{ error() }}</p>
            }

            <button class="btn btn-primario btn-bloque" type="submit" [disabled]="enviando()">
              @if (enviando()) {
                <span class="spinner" aria-hidden="true"></span>
              }
              Guardar contraseña
            </button>
          </form>
        }
      </section>
    </main>
  `,
})
export class Restablecer {
  private readonly auth = inject(AuthService);
  protected readonly token = inject(ActivatedRoute).snapshot.queryParamMap.get('token');

  protected readonly form = inject(NonNullableFormBuilder).group(
    {
      contrasena: ['', [Validators.required, contrasenaFuerte]],
      confirmar: ['', Validators.required],
    },
    { validators: coinciden },
  );
  protected readonly contrasena = toSignal(this.form.controls.contrasena.valueChanges, {
    initialValue: '',
  });
  protected readonly enviando = signal(false);
  protected readonly listo = signal<string | null>(null);
  protected readonly error = signal<string | null>(null);

  guardar(): void {
    if (this.form.invalid || !this.token) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    this.auth.restablecer(this.token, this.form.controls.contrasena.value).subscribe({
      next: (r) => this.listo.set(r.mensaje),
      error: (e) => {
        this.error.set(mensajeDeError(e));
        this.enviando.set(false);
      },
    });
  }
}
