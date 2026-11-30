import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Subject, of, throwError } from 'rxjs';

import { ConocimientoService } from '../../core/conocimiento.service';
import { RespuestaPregunta } from '../../core/modelos';
import { Preguntar } from './preguntar';

const RESPUESTA: RespuestaPregunta = {
  respuesta:
    '1. Revisar que la separación tenga menos de 7 días. 2. Enviar el formato a Administración.',
  encontrado: true,
  citas: [{ id: 'm1', titulo: 'Anular una venta' }],
};

describe('Preguntar', () => {
  const preguntar = vi.fn();

  beforeEach(async () => {
    preguntar.mockReset();
    await TestBed.configureTestingModule({
      imports: [Preguntar],
      providers: [provideRouter([]), { provide: ConocimientoService, useValue: { preguntar } }],
    }).compileComponents();
  });

  async function renderizar() {
    const fixture = TestBed.createComponent(Preguntar);
    await fixture.whenStable();
    return { fixture, html: fixture.nativeElement as HTMLElement };
  }

  it('muestra sugerencias cuando no hay mensajes', async () => {
    const { html } = await renderizar();
    expect(html.querySelectorAll('.sugerencias button').length).toBeGreaterThan(0);
  });

  it('envía la pregunta y muestra la respuesta con la cita enlazada al manual', async () => {
    preguntar.mockReturnValue(of(RESPUESTA));
    const { fixture, html } = await renderizar();

    html.querySelector<HTMLButtonElement>('.sugerencias button')!.click();
    await fixture.whenStable();

    expect(preguntar).toHaveBeenCalledWith('¿Cómo anulo una venta?');
    const burbujas = html.querySelectorAll('.burbuja');
    expect(burbujas[0].textContent).toContain('¿Cómo anulo una venta?');
    expect(burbujas[1].textContent).toContain('Revisar que la separación');
    const cita = html.querySelector<HTMLAnchorElement>('.chip-cita')!;
    expect(cita.textContent).toContain('Anular una venta');
    expect(cita.getAttribute('href')).toBe('/manuales/m1');
  });

  it('muestra un indicador mientras espera y bloquea un segundo envío', async () => {
    const pendiente = new Subject<RespuestaPregunta>();
    preguntar.mockReturnValue(pendiente);
    const { fixture, html } = await renderizar();

    html.querySelector<HTMLButtonElement>('.sugerencias button')!.click();
    await fixture.whenStable();
    expect(html.querySelector('.escribiendo')).not.toBeNull();
    expect(html.querySelector('textarea')!.disabled).toBe(true);

    pendiente.next(RESPUESTA);
    pendiente.complete();
    await fixture.whenStable();
    expect(html.querySelector('.escribiendo')).toBeNull();
  });

  it('si no encuentra nada, sugiere documentar el proceso', async () => {
    preguntar.mockReturnValue(
      of({ respuesta: 'No encontré un manual sobre eso.', encontrado: false, citas: [] }),
    );
    const { fixture, html } = await renderizar();
    html.querySelector<HTMLButtonElement>('.sugerencias button')!.click();
    await fixture.whenStable();
    expect(html.textContent).toContain('No encontré un manual sobre eso.');
    expect(html.querySelector('.chip-cita')).toBeNull();
    expect(html.textContent).toContain('Nuevo manual');
  });

  it('muestra el error del servidor dentro del chat', async () => {
    preguntar.mockReturnValue(
      throwError(
        () =>
          new HttpErrorResponse({
            status: 502,
            error: { detail: 'La IA no pudo responder ahora.' },
          }),
      ),
    );
    const { fixture, html } = await renderizar();
    html.querySelector<HTMLButtonElement>('.sugerencias button')!.click();
    await fixture.whenStable();
    expect(html.querySelector('.burbuja-error')?.textContent).toContain(
      'La IA no pudo responder ahora.',
    );
  });
});
