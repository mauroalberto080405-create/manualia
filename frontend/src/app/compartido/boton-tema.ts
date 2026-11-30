import { Component, computed, inject } from '@angular/core';

import { TemaService } from '../core/tema.service';

@Component({
  selector: 'app-boton-tema',
  template: `
    <button
      type="button"
      class="btn-icono"
      (click)="tema.alternar()"
      [attr.aria-label]="etiqueta()"
      [title]="etiqueta()"
    >
      <span class="icono" aria-hidden="true">{{
        tema.tema() === 'oscuro' ? 'light_mode' : 'dark_mode'
      }}</span>
    </button>
  `,
})
export class BotonTema {
  protected readonly tema = inject(TemaService);
  protected readonly etiqueta = computed(() =>
    this.tema.tema() === 'oscuro' ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro',
  );
}
