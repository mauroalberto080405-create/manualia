import { Component, inject, signal, viewChild } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { BotonTema } from '../../compartido/boton-tema';
import { Turnstile } from '../../compartido/turnstile';
import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';
import { rutaSegura } from '../../core/guards';
import { ToastService } from '../../core/toast.service';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink, Turnstile, BotonTema],
  template: `
    <main class="auth">
      <div class="auth-tema"><app-boton-tema /></div>
      <section class="auth-tarjeta">
        <a routerLink="/" class="marca"><span class="marca-logo">M</span> ManualIA</a>
        <h1>Inicia sesión</h1>
        <p class="texto-suave">Manuales de procesos de Inmobiliaria Valle Verde.</p>

        <form [formGroup]="form" (ngSubmit)="entrar()" novalidate>
          <label class="campo">
            <span>Correo</span>
            <input type="email" formControlName="email" autocomplete="email" />
            @if (form.controls.email.touched && form.controls.email.invalid) {
              <small class="campo-error">Escribe un correo válido.</small>
            }
          </label>

          <label class="campo">
            <span>Contraseña</span>
            <input type="password" formControlName="contrasena" autocomplete="current-password" />
            @if (form.controls.contrasena.touched && form.controls.contrasena.invalid) {
              <small class="campo-error">Escribe tu contraseña.</small>
            }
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
            Entrar
          </button>
        </form>

        <p class="auth-pie">
          <a routerLink="/olvide">¿Olvidaste tu contraseña?</a>
          <span aria-hidden="true">·</span>
          <a routerLink="/registro">Crear cuenta</a>
        </p>
      </section>
    </main>
  `,
})
export class Login {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly ruta = inject(ActivatedRoute);
  private readonly toast = inject(ToastService);
  private readonly turnstile = viewChild.required(Turnstile);

  protected readonly form = inject(NonNullableFormBuilder).group({
    email: ['', [Validators.required, Validators.email]],
    contrasena: ['', Validators.required],
  });
  protected readonly token = signal<string | null>(null);
  protected readonly enviando = signal(false);
  protected readonly error = signal<string | null>(null);

  entrar(): void {
    const token = this.token();
    if (this.form.invalid || !token) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    this.auth.login({ ...this.form.getRawValue(), turnstile_token: token }).subscribe({
      next: (usuario) => {
        this.toast.exito(`¡Hola, ${usuario.nombre}!`);
        void this.router.navigateByUrl(rutaSegura(this.ruta.snapshot.queryParamMap.get('volver')));
      },
      error: (error) => {
        this.error.set(mensajeDeError(error));
        this.enviando.set(false);
        this.turnstile().reiniciar();
      },
    });
  }
}
