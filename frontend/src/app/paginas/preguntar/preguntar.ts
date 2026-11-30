import { Component, ElementRef, computed, inject, signal, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ConocimientoService } from '../../core/conocimiento.service';
import { mensajeDeError } from '../../core/errores';
import { Cita } from '../../core/modelos';

interface MensajeChat {
  id: number;
  rol: 'usuario' | 'asistente';
  texto: string;
  citas?: Cita[];
  encontrado?: boolean;
  error?: boolean;
}

const SUGERENCIAS = [
  '¿Cómo anulo una venta?',
  'Un cliente se arrepintió de comprar el lote, ¿qué hago?',
  '¿Qué hago si el cliente no llega a la visita?',
  '¿Cómo registro un lead nuevo?',
];

@Component({
  selector: 'app-preguntar',
  imports: [RouterLink],
  template: `
    <div class="pagina-cabecera">
      <div>
        <h1>Preguntar</h1>
        <p class="texto-suave">
          Responde solo con los manuales <strong>publicados</strong> y te dice de cuál sacó la
          respuesta.
        </p>
      </div>
    </div>

    <section class="chat panel" aria-label="Conversación con la base de conocimiento">
      <div class="chat-mensajes" #lista aria-live="polite">
        @if (mensajes().length === 0) {
          <div class="chat-vacio">
            <span class="icono icono-grande" aria-hidden="true">forum</span>
            <p>Pregunta como se lo preguntarías a un compañero con experiencia.</p>
            <div class="sugerencias">
              @for (s of sugerencias; track s) {
                <button type="button" class="chip-filtro" (click)="enviar(s)">{{ s }}</button>
              }
            </div>
          </div>
        }

        @for (m of mensajes(); track m.id) {
          <div class="burbuja burbuja-{{ m.rol }}" [class.burbuja-error]="m.error">
            @if (m.rol === 'asistente') {
              <span class="burbuja-autor"
                ><span class="icono" aria-hidden="true">auto_awesome</span> ManualIA</span
              >
            }
            <p class="burbuja-texto">{{ m.texto }}</p>
            @if (m.citas?.length) {
              <div class="citas">
                <span class="texto-suave">Fuente:</span>
                @for (c of m.citas; track c.id) {
                  <a class="chip chip-cita" [routerLink]="['/manuales', c.id]">
                    <span class="icono" aria-hidden="true">description</span> {{ c.titulo }}
                  </a>
                }
              </div>
            }
            @if (m.encontrado === false) {
              <p class="texto-suave burbuja-nota">
                Si este proceso existe, alguien puede documentarlo en
                <a routerLink="/manuales/nuevo">Nuevo manual</a>.
              </p>
            }
          </div>
        }

        @if (pensando()) {
          <div class="burbuja burbuja-asistente" aria-label="ManualIA está buscando la respuesta">
            <span class="escribiendo"><span></span><span></span><span></span></span>
            <span class="texto-suave burbuja-nota">Buscando en los manuales…</span>
          </div>
        }
      </div>

      <form class="chat-entrada" (submit)="$event.preventDefault(); enviar(borrador())">
        <label class="solo-lectores" for="pregunta">Tu pregunta</label>
        <textarea
          id="pregunta"
          rows="2"
          maxlength="500"
          placeholder="Escribe tu pregunta… (Enter para enviar, Shift+Enter para salto de línea)"
          [value]="borrador()"
          (input)="borrador.set($any($event.target).value)"
          (keydown.enter)="alPresionarEnter($any($event))"
          [disabled]="pensando()"
        ></textarea>
        <button
          type="submit"
          class="btn btn-primario"
          [disabled]="!puedeEnviar()"
          aria-label="Enviar pregunta"
        >
          <span class="icono" aria-hidden="true">send</span>
        </button>
      </form>
    </section>
  `,
})
export class Preguntar {
  private readonly servicio = inject(ConocimientoService);
  private readonly lista = viewChild.required<ElementRef<HTMLElement>>('lista');

  protected readonly sugerencias = SUGERENCIAS;
  protected readonly mensajes = signal<MensajeChat[]>([]);
  protected readonly borrador = signal('');
  protected readonly pensando = signal(false);
  protected readonly puedeEnviar = computed(
    () => !this.pensando() && this.borrador().trim().length >= 3,
  );
  private siguienteId = 0;

  alPresionarEnter(evento: KeyboardEvent): void {
    if (evento.shiftKey) return; // Shift+Enter = salto de línea
    evento.preventDefault();
    this.enviar(this.borrador());
  }

  enviar(texto: string): void {
    const pregunta = texto.trim();
    if (pregunta.length < 3 || this.pensando()) return;

    this.agregar({ rol: 'usuario', texto: pregunta });
    this.borrador.set('');
    this.pensando.set(true);

    this.servicio.preguntar(pregunta).subscribe({
      next: (r) => {
        this.pensando.set(false);
        this.agregar({
          rol: 'asistente',
          texto: r.respuesta,
          citas: r.citas,
          encontrado: r.encontrado,
        });
      },
      error: (e) => {
        this.pensando.set(false);
        this.agregar({ rol: 'asistente', texto: mensajeDeError(e), error: true });
      },
    });
  }

  private agregar(mensaje: Omit<MensajeChat, 'id'>): void {
    this.mensajes.update((lista) => [...lista, { ...mensaje, id: ++this.siguienteId }]);
    // Después de que Angular pinte el nuevo mensaje, bajar hasta el final.
    setTimeout(() => {
      const contenedor = this.lista().nativeElement;
      contenedor.scrollTop = contenedor.scrollHeight;
    });
  }
}
