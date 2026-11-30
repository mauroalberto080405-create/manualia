import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';

type Estado = 'verificando' | 'ok' | 'error';

@Component({
  selector: 'app-verificar',
  imports: [RouterLink],
  template: `
    <main class="auth">
      <section class="auth-tarjeta estado-final">
        @switch (estado()) {
          @case ('verificando') {
            <span class="spinner spinner-grande" aria-hidden="true"></span>
            <h1>Verificando tu correo…</h1>
          }
          @case ('ok') {
            <span class="icono icono-grande exito" aria-hidden="true">verified</span>
            <h1>¡Correo verificado!</h1>
            <p>{{ mensaje() }}</p>
            <a routerLink="/login" class="btn btn-primario btn-bloque">Iniciar sesión</a>
          }
          @case ('error') {
            <span class="icono icono-grande peligro" aria-hidden="true">link_off</span>
            <h1>No pudimos verificarte</h1>
            <p>{{ mensaje() }}</p>
            <a routerLink="/registro" class="btn btn-secundario btn-bloque">Volver a registrarme</a>
          }
        }
      </section>
    </main>
  `,
})
export class Verificar implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly ruta = inject(ActivatedRoute);
  protected readonly estado = signal<Estado>('verificando');
  protected readonly mensaje = signal('');

  ngOnInit(): void {
    const token = this.ruta.snapshot.queryParamMap.get('token');
    if (!token) {
      this.estado.set('error');
      this.mensaje.set('El enlace está incompleto. Ábrelo de nuevo desde el correo.');
      return;
    }
    this.auth.verificar(token).subscribe({
      next: (r) => {
        this.mensaje.set(r.mensaje);
        this.estado.set('ok');
      },
      error: (e) => {
        this.mensaje.set(mensajeDeError(e));
        this.estado.set('error');
      },
    });
  }
}
