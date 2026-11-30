import { Component, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { BotonTema } from '../../compartido/boton-tema';
import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';

@Component({
  selector: 'app-olvide',
  imports: [ReactiveFormsModule, RouterLink, BotonTema],
  template: `
    <main class="auth">
      <div class="auth-tema"><app-boton-tema /></div>
      <section class="auth-tarjeta">
        <a routerLink="/" class="marca"><span class="marca-logo">M</span> ManualIA</a>

        @if (respuesta()) {
          <div class="estado-final">
            <span class="icono icono-grande exito" aria-hidden="true">forward_to_inbox</span>
            <h1>Revisa tu correo</h1>
            <p>{{ respuesta() }}</p>
            <a routerLink="/login" class="btn btn-secundario btn-bloque">Volver a iniciar sesión</a>
          </div>
        } @else {
          <h1>¿Olvidaste tu contraseña?</h1>
          <p class="texto-suave">
            Te enviaremos un enlace para elegir una nueva. Vence en 30 minutos.
          </p>

          <form [formGroup]="form" (ngSubmit)="enviar()" novalidate>
            <label class="campo">
              <span>Correo</span>
              <input type="email" formControlName="email" autocomplete="email" />
              @if (form.controls.email.touched && form.controls.email.invalid) {
                <small class="campo-error">Escribe un correo válido.</small>
              }
            </label>

            @if (error()) {
              <p class="alerta alerta-error" role="alert">{{ error() }}</p>
            }

            <button class="btn btn-primario btn-bloque" type="submit" [disabled]="enviando()">
              @if (enviando()) {
                <span class="spinner" aria-hidden="true"></span>
              }
              Enviar enlace
            </button>
          </form>

          <p class="auth-pie"><a routerLink="/login">Volver a iniciar sesión</a></p>
        }
      </section>
    </main>
  `,
})
export class Olvide {
  private readonly auth = inject(AuthService);
  protected readonly form = inject(NonNullableFormBuilder).group({
    email: ['', [Validators.required, Validators.email]],
  });
  protected readonly enviando = signal(false);
  protected readonly respuesta = signal<string | null>(null);
  protected readonly error = signal<string | null>(null);

  enviar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    this.auth.olvide(this.form.controls.email.value).subscribe({
      next: (r) => this.respuesta.set(r.mensaje),
      error: (e) => {
        this.error.set(mensajeDeError(e));
        this.enviando.set(false);
      },
    });
  }
}
