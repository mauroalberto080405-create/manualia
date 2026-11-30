import { NgTemplateOutlet } from '@angular/common';
import { HttpEventType } from '@angular/common/http';
import { Component, OnDestroy, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { mensajeDeError } from '../../core/errores';
import { ManualesService } from '../../core/manuales.service';
import { Manual } from '../../core/modelos';
import { ToastService } from '../../core/toast.service';
import {
  formatearDuracion,
  formatearTamano,
  leerDuracion,
  validarArchivoAudio,
  validarDuracion,
} from './audio';
import { AREAS_SUGERIDAS, EJEMPLOS, EjemploNotas } from './ejemplos';

const MINIMO = 30;
const MAXIMO = 20_000;

type Fase = 'subiendo' | 'procesando';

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
        [disabled]="generando()"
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
        [disabled]="generando()"
        (click)="pestana.set('audio')"
      >
        <span class="icono" aria-hidden="true">mic</span> Subir audio
      </button>
    </div>

    @if (generando()) {
      <div class="panel generando" aria-live="polite" aria-busy="true">
        @if (fase() === 'subiendo') {
          <div class="generando-cabecera">
            <span class="icono" aria-hidden="true">upload</span>
            <div>
              <strong>Subiendo el audio… {{ progreso() }}%</strong>
            </div>
          </div>
          <div
            class="barra-progreso"
            role="progressbar"
            [attr.aria-valuenow]="progreso()"
            aria-valuemin="0"
            aria-valuemax="100"
          >
            <span [style.width.%]="progreso()"></span>
          </div>
        } @else {
          <div class="generando-cabecera">
            <span class="spinner" aria-hidden="true"></span>
            <div>
              <strong>
                {{
                  pestana() === 'audio'
                    ? 'Transcribiendo el audio y redactando el manual…'
                    : 'La IA está redactando tu manual…'
                }}
              </strong>
              <p class="texto-suave">
                {{ segundos() }} s · Si Gemini está saturado puede tardar 1–2 minutos.
              </p>
            </div>
          </div>
        }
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
    } @else if (pestana() === 'audio') {
      <div class="panel">
        <div
          class="zona-audio"
          [class.arrastrando]="arrastrando()"
          (dragover)="$event.preventDefault(); arrastrando.set(true)"
          (dragleave)="arrastrando.set(false)"
          (drop)="soltar($event)"
        >
          <span class="icono icono-grande" aria-hidden="true">upload_file</span>
          <p><strong>Arrastra aquí tu audio</strong> o</p>
          <label class="btn btn-secundario">
            Elegir archivo
            <input
              type="file"
              class="solo-lectores"
              accept=".mp3,.m4a,.wav,audio/mpeg,audio/mp4,audio/x-m4a,audio/wav"
              (change)="elegir($event)"
            />
          </label>
          <small class="texto-suave">MP3, M4A o WAV · hasta 10 MB y 5 minutos</small>
        </div>

        @if (errorArchivo()) {
          <p class="alerta alerta-error" role="alert">{{ errorArchivo() }}</p>
        }

        @if (archivo(); as a) {
          <div class="archivo-elegido">
            <span class="icono" aria-hidden="true">audio_file</span>
            <div class="archivo-datos">
              <strong>{{ a.name }}</strong>
              <span class="texto-suave">
                {{ tamano() }}
                @if (duracion() !== null) {
                  · {{ duracionTexto() }}
                }
              </span>
            </div>
            <button
              type="button"
              class="btn-icono"
              (click)="quitarArchivo()"
              aria-label="Quitar audio"
            >
              <span class="icono" aria-hidden="true">close</span>
            </button>
          </div>
          @if (urlAudio(); as url) {
            <audio class="reproductor" controls [src]="url"></audio>
          }
        }

        <ng-container *ngTemplateOutlet="campoArea" />

        <div class="acciones">
          <button
            type="button"
            class="btn btn-primario"
            [disabled]="!audioValido()"
            (click)="subirAudio()"
          >
            <span class="icono" aria-hidden="true">auto_awesome</span> Transcribir y generar
          </button>
        </div>
        <p class="texto-suave nota-privacidad">
          El audio solo se usa para transcribirlo: se guarda la transcripción, no el archivo.
        </p>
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

        <ng-container *ngTemplateOutlet="campoArea" />

        <div class="acciones">
          <button type="button" class="btn btn-primario" [disabled]="!valido()" (click)="generar()">
            <span class="icono" aria-hidden="true">auto_awesome</span> Generar con IA
          </button>
        </div>
      </div>
    }

    <ng-template #campoArea>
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
    </ng-template>
  `,
  imports: [NgTemplateOutlet],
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
  protected readonly area = signal('');
  protected readonly generando = signal(false);
  protected readonly fase = signal<Fase>('procesando');
  protected readonly segundos = signal(0);

  // --- Notas ---
  protected readonly notas = signal('');
  protected readonly largo = computed(() => this.notas().trim().length);
  protected readonly valido = computed(() => this.largo() >= MINIMO && this.largo() <= MAXIMO);

  // --- Audio ---
  protected readonly archivo = signal<File | null>(null);
  protected readonly duracion = signal<number | null>(null);
  protected readonly errorArchivo = signal<string | null>(null);
  protected readonly urlAudio = signal<string | null>(null);
  protected readonly arrastrando = signal(false);
  protected readonly progreso = signal(0);
  protected readonly tamano = computed(() => {
    const a = this.archivo();
    return a ? formatearTamano(a.size) : '';
  });
  protected readonly duracionTexto = computed(() => {
    const d = this.duracion();
    return d === null ? '' : formatearDuracion(d);
  });
  protected readonly audioValido = computed(() => this.archivo() !== null && !this.errorArchivo());

  private reloj?: ReturnType<typeof setInterval>;

  usarEjemplo(ejemplo: EjemploNotas): void {
    this.notas.set(ejemplo.notas);
    this.area.set(ejemplo.area);
  }

  generar(): void {
    if (!this.valido()) return;
    this.empezar('procesando');
    this.servicio.crearDesdeTexto(this.notas().trim(), this.area().trim() || null).subscribe({
      next: (manual) => this.terminar(manual),
      error: (e) => this.fallar(e), // las notas se conservan para reintentar
    });
  }

  elegir(evento: Event): void {
    const input = evento.target as HTMLInputElement;
    const archivo = input.files?.[0];
    input.value = ''; // permite volver a elegir el mismo archivo
    if (archivo) void this.tomarArchivo(archivo);
  }

  soltar(evento: DragEvent): void {
    evento.preventDefault();
    this.arrastrando.set(false);
    const archivo = evento.dataTransfer?.files?.[0];
    if (archivo) void this.tomarArchivo(archivo);
  }

  quitarArchivo(): void {
    this.liberarUrl();
    this.archivo.set(null);
    this.duracion.set(null);
    this.errorArchivo.set(null);
  }

  subirAudio(): void {
    const archivo = this.archivo();
    if (!archivo || this.errorArchivo()) return;
    this.empezar('subiendo');
    this.progreso.set(0);

    this.servicio.crearDesdeAudio(archivo, this.area().trim() || null).subscribe({
      next: (evento) => {
        if (evento.type === HttpEventType.UploadProgress) {
          const porcentaje = evento.total ? Math.round((100 * evento.loaded) / evento.total) : 0;
          this.progreso.set(porcentaje);
          if (porcentaje >= 100) this.fase.set('procesando'); // ya subió: ahora trabaja la IA
        } else if (evento.type === HttpEventType.Response && evento.body) {
          this.terminar(evento.body);
        }
      },
      error: (e) => this.fallar(e), // el archivo se conserva para reintentar
    });
  }

  private async tomarArchivo(archivo: File): Promise<void> {
    this.quitarArchivo();
    this.archivo.set(archivo);
    const error = validarArchivoAudio(archivo);
    if (error) {
      this.errorArchivo.set(error);
      return;
    }
    this.urlAudio.set(URL.createObjectURL(archivo)); // para escucharlo antes de subirlo
    const duracion = await leerDuracion(archivo);
    if (this.archivo() !== archivo) return; // el usuario ya eligió otro
    this.duracion.set(duracion);
    this.errorArchivo.set(validarDuracion(duracion));
  }

  private empezar(fase: Fase): void {
    this.generando.set(true);
    this.fase.set(fase);
    this.segundos.set(0);
    this.reloj = setInterval(() => this.segundos.update((s) => s + 1), 1000);
  }

  private terminar(manual: Manual): void {
    this.detenerReloj();
    this.toast.exito('Borrador creado. Revísalo antes de publicarlo.');
    void this.router.navigate(['/manuales', manual.id, 'editar']);
  }

  private fallar(error: unknown): void {
    this.detenerReloj();
    this.generando.set(false);
    this.toast.error(mensajeDeError(error));
  }

  private detenerReloj(): void {
    clearInterval(this.reloj);
  }

  private liberarUrl(): void {
    const url = this.urlAudio();
    if (url) URL.revokeObjectURL(url);
    this.urlAudio.set(null);
  }

  ngOnDestroy(): void {
    this.detenerReloj();
    this.liberarUrl();
  }
}
