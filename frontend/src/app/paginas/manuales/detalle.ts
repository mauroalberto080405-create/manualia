import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';
import { ManualesService } from '../../core/manuales.service';
import { Manual } from '../../core/modelos';
import { ToastService } from '../../core/toast.service';
import { mensajeConfirmarPublicacion, puedeModificar } from './permisos';

@Component({
  selector: 'app-detalle-manual',
  imports: [RouterLink, DatePipe],
  template: `
    <a routerLink="/manuales" class="volver"
      ><span class="icono" aria-hidden="true">arrow_back</span> Manuales</a
    >

    @if (cargando()) {
      <article class="documento esqueleto-documento" aria-busy="true">
        <span class="esqueleto" style="width: 30%"></span>
        <span class="esqueleto esqueleto-titulo"></span>
        <span class="esqueleto"></span>
        <span class="esqueleto" style="width: 60%"></span>
      </article>
    } @else if (manual(); as m) {
      <div class="documento-acciones">
        @if (m.url_google_doc) {
          <a class="btn btn-secundario" [href]="m.url_google_doc" target="_blank" rel="noopener">
            <span class="icono" aria-hidden="true">open_in_new</span> Abrir en Google Docs
          </a>
        }
        @if (puedeEditar()) {
          <a class="btn btn-secundario" [routerLink]="['/manuales', m.id, 'editar']">
            <span class="icono" aria-hidden="true">edit</span> Editar
          </a>
          <button
            type="button"
            class="btn btn-peligro-suave"
            [disabled]="borrando()"
            (click)="borrar(m)"
          >
            <span class="icono" aria-hidden="true">delete</span> Borrar
          </button>
        }
        @if (auth.esAdmin()) {
          <button
            type="button"
            class="btn btn-primario"
            [disabled]="publicando()"
            (click)="publicar(m)"
          >
            @if (publicando()) {
              <span class="spinner" aria-hidden="true"></span> Publicando…
            } @else {
              <span class="icono" aria-hidden="true">publish</span>
              {{ m.estado === 'publicado' ? 'Volver a publicar' : 'Publicar' }}
            }
          </button>
        }
      </div>

      <article class="documento">
        <header class="documento-cabecera">
          <div class="tarjeta-meta">
            <span class="chip">{{ m.contenido.area }}</span>
            <span class="estado estado-{{ m.estado }}">{{ m.estado }}</span>
          </div>
          <h1>{{ m.contenido.titulo }}</h1>
          <p class="objetivo">{{ m.contenido.objetivo }}</p>
          <dl class="ficha">
            <div>
              <dt>Alcance</dt>
              <dd>{{ m.contenido.alcance || '—' }}</dd>
            </div>
            <div>
              <dt>Tiempo estimado</dt>
              <dd>
                {{
                  m.contenido.tiempo_estimado_min !== null
                    ? m.contenido.tiempo_estimado_min + ' min'
                    : '(por confirmar)'
                }}
              </dd>
            </div>
            <div>
              <dt>Actualizado</dt>
              <dd>{{ m.actualizado_en | date: 'd MMM y, HH:mm' }}</dd>
            </div>
          </dl>
        </header>

        @if (m.contenido.responsables.length) {
          <section>
            <h2>Responsables</h2>
            <ul class="etiquetas">
              @for (r of m.contenido.responsables; track $index) {
                <li class="chip">{{ r }}</li>
              }
            </ul>
          </section>
        }

        @if (m.contenido.requisitos_previos.length) {
          <section>
            <h2>Antes de empezar</h2>
            <ul class="lista-check">
              @for (r of m.contenido.requisitos_previos; track $index) {
                <li>{{ r }}</li>
              }
            </ul>
          </section>
        }

        <section>
          <h2>Pasos</h2>
          <ol class="pasos">
            @for (p of m.contenido.pasos; track p.numero) {
              <li class="paso">
                <span class="paso-numero" aria-hidden="true">{{ p.numero }}</span>
                <div>
                  <h3>{{ p.accion }}</h3>
                  @if (p.detalle) {
                    <p>{{ p.detalle }}</p>
                  }
                  @if (p.responsable) {
                    <p class="paso-responsable">
                      <span class="icono" aria-hidden="true">person</span> {{ p.responsable }}
                    </p>
                  }
                </div>
              </li>
            }
          </ol>
        </section>

        @if (m.contenido.advertencias.length) {
          <section class="advertencias" aria-label="Advertencias">
            <h2><span class="icono" aria-hidden="true">warning</span> Advertencias</h2>
            <ul>
              @for (a of m.contenido.advertencias; track $index) {
                <li>{{ a }}</li>
              }
            </ul>
          </section>
        }

        @if (m.contenido.preguntas_frecuentes.length) {
          <section>
            <h2>Preguntas frecuentes</h2>
            @for (f of m.contenido.preguntas_frecuentes; track $index) {
              <details class="faq">
                <summary>{{ f.pregunta }}</summary>
                <p>{{ f.respuesta }}</p>
              </details>
            }
          </section>
        }
      </article>
    } @else {
      <div class="vacio">
        <span class="icono icono-grande" aria-hidden="true">search_off</span>
        <h2>No encontramos este manual</h2>
        <a routerLink="/manuales" class="btn btn-secundario">Volver a la lista</a>
      </div>
    }
  `,
})
export class DetalleManual {
  /** Viene de la ruta /manuales/:id gracias a withComponentInputBinding(). */
  readonly id = input.required<string>();

  private readonly servicio = inject(ManualesService);
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  protected readonly manual = signal<Manual | null>(null);
  protected readonly cargando = signal(true);
  protected readonly borrando = signal(false);
  protected readonly publicando = signal(false);
  protected readonly puedeEditar = computed(() =>
    puedeModificar(this.manual(), this.auth.usuario()),
  );

  constructor() {
    effect(() => {
      const id = this.id();
      untracked(() => this.cargar(id));
    });
  }

  borrar(manual: Manual): void {
    if (!confirm(`¿Borrar "${manual.titulo}"? Esta acción no se puede deshacer.`)) return;
    this.borrando.set(true);
    this.servicio.borrar(manual.id).subscribe({
      next: () => {
        this.toast.exito('Manual borrado');
        void this.router.navigate(['/manuales']);
      },
      error: (e) => {
        this.toast.error(mensajeDeError(e));
        this.borrando.set(false);
      },
    });
  }

  publicar(manual: Manual): void {
    if (!confirm(mensajeConfirmarPublicacion(manual.titulo, manual.estado === 'publicado'))) return;
    this.publicando.set(true);
    this.servicio.publicar(manual.id).subscribe({
      next: (actualizado) => {
        this.manual.set(actualizado);
        this.publicando.set(false);
        this.toast.exito('Publicado: se creó el Google Doc y se avisó al equipo por correo.');
      },
      error: (e) => {
        this.publicando.set(false);
        this.toast.error(mensajeDeError(e));
      },
    });
  }

  private cargar(id: string): void {
    this.cargando.set(true);
    this.servicio.obtener(id).subscribe({
      next: (m) => {
        this.manual.set(m);
        this.cargando.set(false);
      },
      error: (e) => {
        this.manual.set(null);
        this.cargando.set(false);
        if (e?.status !== 404) this.toast.error(mensajeDeError(e));
      },
    });
  }
}
