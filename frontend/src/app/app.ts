import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { Toasts } from './compartido/toasts';
import { TemaService } from './core/tema.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Toasts],
  template: `
    <router-outlet />
    <app-toasts />
  `,
})
export class App {
  // Se inyecta aquí para aplicar el tema guardado desde el primer render.
  protected readonly tema = inject(TemaService);
}
