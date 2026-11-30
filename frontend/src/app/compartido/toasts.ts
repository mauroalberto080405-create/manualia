import { Component, inject } from '@angular/core';

import { ToastService } from '../core/toast.service';

const ICONOS = { exito: 'check_circle', error: 'error', info: 'info' } as const;

@Component({
  selector: 'app-toasts',
  template: `
    <div class="toasts" aria-live="polite">
      @for (toast of servicio.toasts(); track toast.id) {
        <div
          class="toast toast-{{ toast.tipo }}"
          [attr.role]="toast.tipo === 'error' ? 'alert' : 'status'"
        >
          <span class="icono" aria-hidden="true">{{ iconos[toast.tipo] }}</span>
          <span>{{ toast.texto }}</span>
          <button
            type="button"
            class="toast-cerrar"
            (click)="servicio.cerrar(toast.id)"
            aria-label="Cerrar aviso"
          >
            <span class="icono" aria-hidden="true">close</span>
          </button>
        </div>
      }
    </div>
  `,
})
export class Toasts {
  protected readonly servicio = inject(ToastService);
  protected readonly iconos = ICONOS;
}
