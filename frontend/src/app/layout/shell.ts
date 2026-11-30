import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { BotonTema } from '../compartido/boton-tema';
import { AuthService } from '../core/auth.service';
import { ToastService } from '../core/toast.service';

/** Marco de las páginas privadas: barra superior + contenido. */
@Component({
  selector: 'app-shell',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, BotonTema],
  template: `
    <a class="saltar" href="#contenido">Saltar al contenido</a>
    <header class="barra">
      <a routerLink="/manuales" class="marca"
        ><span class="marca-logo">M</span> <span class="marca-texto">ManualIA</span></a
      >
      <nav class="barra-nav" aria-label="Principal">
        <a
          routerLink="/manuales"
          routerLinkActive="activo"
          [routerLinkActiveOptions]="{ exact: true }"
        >
          <span class="icono" aria-hidden="true">menu_book</span> <span>Manuales</span>
        </a>
        <a routerLink="/manuales/nuevo" routerLinkActive="activo">
          <span class="icono" aria-hidden="true">add_circle</span> <span>Nuevo</span>
        </a>
        <a routerLink="/preguntar" routerLinkActive="activo">
          <span class="icono" aria-hidden="true">forum</span> <span>Preguntar</span>
        </a>
      </nav>
      <div class="barra-derecha">
        <app-boton-tema />
        @if (auth.usuario(); as usuario) {
          <span class="usuario">
            <span class="usuario-nombre">{{ usuario.nombre }}</span>
            <span class="chip chip-{{ usuario.rol }}">{{ usuario.rol }}</span>
          </span>
        }
        <button
          type="button"
          class="btn-icono"
          (click)="salir()"
          aria-label="Cerrar sesión"
          title="Cerrar sesión"
        >
          <span class="icono" aria-hidden="true">logout</span>
        </button>
      </div>
    </header>
    <main id="contenido" class="contenido">
      <router-outlet />
    </main>
  `,
})
export class Shell {
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  salir(): void {
    this.auth.logout().subscribe({
      complete: () => this.irAlLogin(),
      error: () => this.irAlLogin(),
    });
  }

  private irAlLogin(): void {
    this.toast.info('Sesión cerrada');
    void this.router.navigate(['/login']);
  }
}
