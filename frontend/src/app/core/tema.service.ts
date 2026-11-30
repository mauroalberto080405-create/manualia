import { Injectable, effect, signal } from '@angular/core';

export type Tema = 'claro' | 'oscuro';
const CLAVE = 'manualia-tema';

@Injectable({ providedIn: 'root' })
export class TemaService {
  readonly tema = signal<Tema>(this.temaInicial());

  constructor() {
    // Cada vez que cambia el tema: se aplica al <html> y se recuerda para la próxima visita.
    effect(() => {
      const tema = this.tema();
      document.documentElement.dataset['theme'] = tema;
      try {
        localStorage.setItem(CLAVE, tema);
      } catch {
        /* modo privado o almacenamiento bloqueado: no pasa nada */
      }
    });
  }

  alternar(): void {
    this.tema.update((t) => (t === 'claro' ? 'oscuro' : 'claro'));
  }

  private temaInicial(): Tema {
    try {
      const guardado = localStorage.getItem(CLAVE);
      if (guardado === 'claro' || guardado === 'oscuro') return guardado;
    } catch {
      /* sin almacenamiento */
    }
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'oscuro' : 'claro';
  }
}
