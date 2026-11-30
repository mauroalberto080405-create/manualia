import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';

import { authInterceptor } from './auth.interceptor';
import { AuthService } from './auth.service';
import { API_URL } from './config';
import { Usuario } from './modelos';

const USUARIO: Usuario = {
  id: 'u1',
  nombre: 'Ana',
  email: 'ana@ejemplo.com',
  rol: 'editor',
  verificado: true,
};
const NO_AUTORIZADO = { status: 401, statusText: 'Unauthorized' };

describe('authInterceptor', () => {
  let http: HttpClient;
  let backend: HttpTestingController;
  let router: Router;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
        provideRouter([]),
      ],
    });
    http = TestBed.inject(HttpClient);
    backend = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
    vi.spyOn(router, 'navigate').mockResolvedValue(true);
  });

  afterEach(() => backend.verify());

  it('envía las cookies (withCredentials) a nuestra API', () => {
    http.get(`${API_URL}/manuales`).subscribe();
    const req = backend.expectOne(`${API_URL}/manuales`);
    expect(req.request.withCredentials).toBe(true);
    req.flush([]);
  });

  it('NO envía cookies a otros dominios', () => {
    http.get('https://otro-sitio.com/datos').subscribe();
    const req = backend.expectOne('https://otro-sitio.com/datos');
    expect(req.request.withCredentials).toBe(false);
    req.flush({});
  });

  it('ante un 401 pide un refresh y reintenta la petición original', () => {
    let respuesta: unknown;
    http.get(`${API_URL}/manuales`).subscribe((r) => (respuesta = r));

    backend.expectOne(`${API_URL}/manuales`).flush({ detail: 'No autenticado' }, NO_AUTORIZADO);
    backend.expectOne(`${API_URL}/auth/refresh`).flush(USUARIO);
    backend.expectOne(`${API_URL}/manuales`).flush([{ id: 'm1' }]);

    expect(respuesta).toEqual([{ id: 'm1' }]);
  });

  it('si el refresh también falla, limpia la sesión y manda al login', () => {
    const auth = TestBed.inject(AuthService);
    let error: unknown;
    http.get(`${API_URL}/manuales`).subscribe({ error: (e) => (error = e) });

    backend.expectOne(`${API_URL}/manuales`).flush({}, NO_AUTORIZADO);
    backend.expectOne(`${API_URL}/auth/refresh`).flush({}, NO_AUTORIZADO);

    expect(error).toBeTruthy();
    expect(auth.usuario()).toBeNull();
    expect(router.navigate).toHaveBeenCalledWith(['/login'], expect.anything());
  });

  it('no intenta refresh cuando falla el propio login (evita bucles)', () => {
    http.post(`${API_URL}/auth/login`, {}).subscribe({ error: () => undefined });
    backend
      .expectOne(`${API_URL}/auth/login`)
      .flush({ detail: 'Credenciales inválidas' }, NO_AUTORIZADO);
    backend.expectNone(`${API_URL}/auth/refresh`);
  });
});
