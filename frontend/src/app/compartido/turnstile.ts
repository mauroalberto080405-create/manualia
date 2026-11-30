import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  inject,
  output,
  signal,
  viewChild,
} from '@angular/core';

import { TURNSTILE_SITE_KEY } from '../core/config';
import { TemaService } from '../core/tema.service';

interface ApiTurnstile {
  render(contenedor: HTMLElement, opciones: Record<string, unknown>): string;
  reset(widgetId: string): void;
  remove(widgetId: string): void;
}

declare global {
  interface Window {
    turnstile?: ApiTurnstile;
  }
}

let cargaDelScript: Promise<void> | null = null;

/** Carga el script de Cloudflare una sola vez, aunque haya varios widgets. */
function cargarTurnstile(): Promise<void> {
  if (window.turnstile) return Promise.resolve();
  cargaDelScript ??= new Promise<void>((resolver, rechazar) => {
    const script = document.createElement('script');
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    script.async = true;
    script.onload = () => resolver();
    script.onerror = () => {
      cargaDelScript = null;
      rechazar(new Error('No se pudo cargar Turnstile'));
    };
    document.head.appendChild(script);
  });
  return cargaDelScript;
}

/**
 * Widget anti-bots. Emite el token cuando el usuario pasa la verificación
 * (o null si vence). El token se valida SIEMPRE en el backend.
 */
@Component({
  selector: 'app-turnstile',
  template: `
    <div #contenedor class="turnstile"></div>
    @if (fallo()) {
      <p class="campo-error">
        No se pudo cargar la verificación anti-bots. Revisa tu conexión y recarga la página.
      </p>
    }
  `,
})
export class Turnstile implements AfterViewInit, OnDestroy {
  readonly token = output<string | null>();

  private readonly contenedor = viewChild.required<ElementRef<HTMLElement>>('contenedor');
  private readonly tema = inject(TemaService);
  protected readonly fallo = signal(false);
  private widgetId: string | null = null;

  async ngAfterViewInit(): Promise<void> {
    try {
      await cargarTurnstile();
      this.widgetId = window.turnstile!.render(this.contenedor().nativeElement, {
        sitekey: TURNSTILE_SITE_KEY,
        language: 'es',
        theme: this.tema.tema() === 'oscuro' ? 'dark' : 'light',
        callback: (token: string) => this.token.emit(token),
        'expired-callback': () => this.token.emit(null),
        'error-callback': () => this.token.emit(null),
      });
    } catch {
      this.fallo.set(true);
    }
  }

  /** Cada token sirve una sola vez: tras un intento fallido hay que pedir uno nuevo. */
  reiniciar(): void {
    if (this.widgetId) window.turnstile?.reset(this.widgetId);
    this.token.emit(null);
  }

  ngOnDestroy(): void {
    if (this.widgetId) window.turnstile?.remove(this.widgetId);
  }
}
