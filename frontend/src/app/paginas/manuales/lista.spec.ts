import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { ManualesService } from '../../core/manuales.service';
import { ManualResumen } from '../../core/modelos';
import { ListaManuales } from './lista';

const MANUALES: ManualResumen[] = [
  {
    id: 'm1',
    titulo: 'Anular una venta',
    area: 'Ventas',
    objetivo: 'Revertir una separación',
    estado: 'borrador',
    fuente: 'texto',
    autor_id: 'u1',
    actualizado_en: '2026-11-30T10:00:00Z',
  },
  {
    id: 'm2',
    titulo: 'Enviar el reporte semanal',
    area: 'Administración',
    objetivo: 'Informar avances',
    estado: 'publicado',
    fuente: 'texto',
    autor_id: 'u1',
    actualizado_en: '2026-11-29T10:00:00Z',
  },
];

describe('ListaManuales', () => {
  const listar = vi.fn(() => of(MANUALES));

  beforeEach(async () => {
    listar.mockClear();
    await TestBed.configureTestingModule({
      imports: [ListaManuales],
      providers: [provideRouter([]), { provide: ManualesService, useValue: { listar } }],
    }).compileComponents();
  });

  async function renderizar() {
    const fixture = TestBed.createComponent(ListaManuales);
    await fixture.whenStable();
    return { fixture, html: fixture.nativeElement as HTMLElement };
  }

  it('muestra una tarjeta por manual con su estado', async () => {
    const { html } = await renderizar();
    const tarjetas = html.querySelectorAll('.tarjeta-manual');
    expect(tarjetas.length).toBe(2);
    expect(tarjetas[0].textContent).toContain('Anular una venta');
    expect(tarjetas[0].querySelector('.estado')?.textContent).toContain('borrador');
    expect(tarjetas[0].getAttribute('href')).toBe('/manuales/m1');
  });

  it('filtra por área al tocar un chip', async () => {
    const { fixture, html } = await renderizar();
    const chip = [...html.querySelectorAll<HTMLButtonElement>('.chip-filtro')].find(
      (b) => b.textContent?.trim() === 'Administración',
    );
    chip!.click();
    await fixture.whenStable();

    const tarjetas = html.querySelectorAll('.tarjeta-manual');
    expect(tarjetas.length).toBe(1);
    expect(tarjetas[0].textContent).toContain('Enviar el reporte semanal');
  });

  it('cambiar el estado vuelve a consultar al backend con el filtro', async () => {
    const { fixture, html } = await renderizar();
    const select = html.querySelector('select')!;
    select.value = 'publicado';
    select.dispatchEvent(new Event('change'));
    await fixture.whenStable();

    expect(listar).toHaveBeenLastCalledWith({ q: '', estado: 'publicado' });
  });

  it('muestra un estado vacío si no hay manuales', async () => {
    listar.mockReturnValueOnce(of([]));
    const { html } = await renderizar();
    expect(html.textContent).toContain('Aún no hay manuales');
  });
});
