import { Component, inject, signal, viewChild } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { BotonTema } from '../../compartido/boton-tema';
import { ReglasContrasena, contrasenaFuerte } from '../../compartido/contrasena';
import { Turnstile } from '../../compartido/turnstile';
import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';

@Component({
  selector: 'app-registro',
  imports: [ReactiveFormsModule, RouterLink, Turnstile, ReglasContrasena, BotonTema],
  template: `
    <main class="auth">
      <div class="auth-tema"><app-boton-tema /></div>
      <section class="auth-tarjeta">
        <a routerLink="/" class="marca"><span class="marca-logo">M</span> ManualIA</a>

        @if (enviado()) {
          <div class="estado-final">
            <span class="icono icono-grande exito" aria-hidden="true">mark_email_read</span>
            <h1>Revisa tu correo</h1>
            <p>
              Te enviamos un enlace a <strong>{{ form.controls.email.value }}</strong> para activar
              tu cuenta. Vence en 24 horas.
            </p>
            <a routerLink="/login" class="btn btn-secundario btn-bloque">Ir a iniciar sesión</a>
          </div>
        } @else {
          <h1>Crea tu cuenta</h1>
          <p class="texto-suave">Las cuentas nuevas empiezan con rol de editor.</p>

          <form [formGroup]="form" (ngSubmit)="registrar()" novalidate>
            <label class="campo">
              <span>Nombre</span>
              <input type="text" formControlName="nombre" autocomplete="name" />
              @if (form.controls.nombre.touched && form.controls.nombre.invalid) {
                <small class="campo-error">Escribe tu nombre (mínimo 2 letras).</small>
              }
            </label>

            <label class="campo">
              <span>Correo</span>
              <input type="email" formControlName="email" autocomplete="email" />
              @if (form.controls.email.touched && form.controls.email.invalid) {
                <small class="campo-error">Escribe un correo válido.</small>
              }
            </label>

            <label class="campo">
              <span>Contraseña</span>
              <input type="password" formControlName="contrasena" autocomplete="new-password" />
              <app-reglas-contrasena [valor]="contrasena()" />
            </label>

            <app-turnstile (token)="token.set($event)" />

            @if (error()) {
              <p class="alerta alerta-error" role="alert">{{ error() }}</p>
            }

            <button
              class="btn btn-primario btn-bloque"
              type="submit"
              [disabled]="enviando() || !token()"
            >
              @if (enviando()) {
                <span class="spinner" aria-hidden="true"></span>
              }
              Crear cuenta
            </button>
          </form>

          <p class="auth-pie">¿Ya tienes cuenta? <a routerLink="/login">Inicia sesión</a></p>
        }
      </section>
    </main>
  `,
})
export class Registro {
  private readonly auth = inject(AuthService);
  private readonly turnstile = viewChild(Turnstile);

  protected readonly form = inject(NonNullableFormBuilder).group({
    nombre: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(100)]],
    email: ['', [Validators.required, Validators.email]],
    contrasena: ['', [Validators.required, contrasenaFuerte]],
  });
  protected readonly contrasena = toSignal(this.form.controls.contrasena.valueChanges, {
    initialValue: '',
  });
  protected readonly token = signal<string | null>(null);
  protected readonly enviando = signal(false);
  protected readonly enviado = signal(false);
  protected readonly error = signal<string | null>(null);

  registrar(): void {
    const token = this.token();
    if (this.form.invalid || !token) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    this.auth.registro({ ...this.form.getRawValue(), turnstile_token: token }).subscribe({
      next: () => this.enviado.set(true),
      error: (error) => {
        this.error.set(mensajeDeError(error));
        this.enviando.set(false);
        this.turnstile()?.reiniciar();
      },
    });
  }
}
