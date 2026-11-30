import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { App } from './app';
import { ToastService } from './core/toast.service';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([])],
    }).compileComponents();
  });

  it('se crea y aplica un tema al <html>', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    expect(fixture.componentInstance).toBeTruthy();
    expect(['claro', 'oscuro']).toContain(document.documentElement.dataset['theme']);
  });

  it('muestra los avisos (toasts)', async () => {
    const fixture = TestBed.createComponent(App);
    TestBed.inject(ToastService).exito('Manual guardado');
    await fixture.whenStable();
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Manual guardado');
  });
});
