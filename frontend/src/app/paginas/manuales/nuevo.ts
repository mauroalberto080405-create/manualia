import { Component, OnDestroy, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { mensajeDeError } from '../../core/errores';
import { ManualesService } from '../../core/manuales.service';
import { ToastService } from '../../core/toast.service';
import { AREAS_SUGERIDAS, EJEMPLOS, EjemploNotas } from './ejemplos';

const MINIMO = 30;
const MAXIMO = 20_000;

@Component({
  selector: 'app-nuevo-manual',
  template: `
    <div class="pagina-cabecera">
      <div>
        <h1>Nuevo manual</h1>
        <p class="texto-suave">La IA redacta un borrador; tú lo revisas antes de publicarlo.</p>
      </div>
    </div>

    <div class="pestanas" role="tablist">
      <button
        type="button"
        role="tab"
        class="pestana"
        [class.activa]="pestana() === 'notas'"
        [attr.aria-selected]="pestana() === 'notas'"
        (click)="pestana.set('notas')"
      >
        <span class="icono" aria-hidden="true">edit_note</span> Escribir notas
      </button>
      <button
        type="button"
        role="tab"
        class="pestana"
        [class.activa]="pestana() === 'audio'"
        [attr.aria-selected]="pestana() === 'audio'"
        (click)="pestana.set('audio')"
      >
        <span class="icono" aria-hidden="true">mic</span> Subir audio
      </button>
    </div>

    @if (pestana() === 'audio') {
      <div class="panel vacio">
        <span class="icono icono-grande" aria-hidden="true">graphic_eq</span>
        <h2>Próximamente</h2>
        <p>
          Subir un audio (mp3, m4a o wav de hasta 5 minutos) llega en la Fase 6. Por ahora, escribe
          o pega tus notas.
        </p>
      </div>
    } @else if (generando()) {
      <div class="panel generando" aria-live="polite" aria-busy="true">
        <div class="generando-cabecera">
          <span class="spinner" aria-hidden="true"></span>
          <div>
            <strong>La IA está redactando tu manual…</strong>
            <p class="texto-suave">
              {{ segundos() }} s · Si Gemini está saturado puede tardar 1–2 minutos.
            </p>
          </div>
        </div>
        <div class="documento esqueleto-documento">
          <span class="esqueleto esqueleto-titulo"></span>
          <span class="esqueleto" style="width: 85%"></span>
          @for (i of [1, 2, 3, 4]; track i) {
            <div class="esqueleto-paso">
              <span class="esqueleto esqueleto-numero"></span><span class="esqueleto"></span>
            </div>
          }
        </div>
      </div>
    } @else {
      <div class="panel">
        <div class="ejemplos">
          <span class="texto-suave">¿Sin notas a mano? Prueba un ejemplo:</span>
          @for (e of ejemplos; track e.titulo) {
            <button type="button" class="chip-filtro" (click)="usarEjemplo(e)">
              {{ e.titulo }}
            </button>
          }
        </div>

        <label class="campo">
          <span>Notas del proceso</span>
          <textarea
            rows="12"
            placeholder="Describe el proceso como se lo contarías a un compañero nuevo: qué se hace, en qué orden, quién lo hace y qué cuidados hay que tener…"
            [value]="notas()"
            (input)="notas.set($any($event.target).value)"
          ></textarea>
          <small class="contador" [class.campo-error]="largo() > 0 && !valido()">
            {{ largo() }} / {{ maximo }} caracteres
            @if (largo() > 0 && largo() < minimo) {
              · mínimo {{ minimo }}
            }
          </small>
        </label>

        <label class="campo campo-corto">
          <span>Área <span class="texto-suave">(opcional)</span></span>
          <input
            type="text"
            list="areas"
            placeholder="Ventas, Administración…"
            [value]="area()"
            (input)="area.set($any($event.target).value)"
          />
          <datalist id="areas">
            @for (a of areas; track a) {
              <option [value]="a"></option>
            }
          </datalist>
        </label>

        <div class="acciones">
          <button type="button" class="btn btn-primario" [disabled]="!valido()" (click)="generar()">
            <span class="icono" aria-hidden="true">auto_awesome</span> Generar con IA
          </button>
        </div>
      </div>
    }
  `,
})
export class NuevoManual implements OnDestroy {
  private readonly servicio = inject(ManualesService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  protected readonly ejemplos = EJEMPLOS;
  protected readonly areas = AREAS_SUGERIDAS;
  protected readonly minimo = MINIMO;
  protected readonly maximo = MAXIMO;

  protected readonly pestana = signal<'notas' | 'audio'>('notas');
  protected readonly notas = signal('');
  protected readonly area = signal('');
  protected readonly generando = signal(false);
  protected readonly segundos = signal(0);

  protected readonly largo = computed(() => this.notas().trim().length);
  protected readonly valido = computed(() => this.largo() >= MINIMO && this.largo() <= MAXIMO);

  private reloj?: ReturnType<typeof setInterval>;

  usarEjemplo(ejemplo: EjemploNotas): void {
    this.notas.set(ejemplo.notas);
    this.area.set(ejemplo.area);
  }

  generar(): void {
    if (!this.valido()) return;
    this.generando.set(true);
    this.segundos.set(0);
    this.reloj = setInterval(() => this.segundos.update((s) => s + 1), 1000);

    this.servicio.crearDesdeTexto(this.notas().trim(), this.area().trim() || null).subscribe({
      next: (manual) => {
        this.detenerReloj();
        this.toast.exito('Borrador creado. Revísalo antes de publicarlo.');
        void this.router.navigate(['/manuales', manual.id, 'editar']);
      },
      error: (e) => {
        this.detenerReloj();
        this.generando.set(false);
        this.toast.error(mensajeDeError(e)); // las notas se conservan para reintentar
      },
    });
  }

  private detenerReloj(): void {
    clearInterval(this.reloj);
  }

  ngOnDestroy(): void {
    this.detenerReloj();
  }
}
