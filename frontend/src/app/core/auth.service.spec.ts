import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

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
const DATOS_LOGIN = { email: 'ana@ejemplo.com', contrasena: 'Secreta123', turnstile_token: 'x' };

describe('AuthService', () => {
  let auth: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    auth = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify()); // falla si quedó alguna petición sin responder

  it('login guarda al usuario y lo marca como logueado', () => {
    auth.login(DATOS_LOGIN).subscribe();
    const req = http.expectOne(`${API_URL}/auth/login`);
    expect(req.request.body).toEqual(DATOS_LOGIN);
    req.flush(USUARIO);

    expect(auth.usuario()).toEqual(USUARIO);
    expect(auth.logueado()).toBe(true);
    expect(auth.esAdmin()).toBe(false);
  });

  it('logout limpia la sesión aunque el servidor falle', () => {
    auth.login(DATOS_LOGIN).subscribe();
    http.expectOne(`${API_URL}/auth/login`).flush(USUARIO);

    auth.logout().subscribe({ error: () => undefined });
    http.expectOne(`${API_URL}/auth/logout`).flush({}, { status: 500, statusText: 'Error' });

    expect(auth.usuario()).toBeNull();
  });

  it('asegurarSesion deja al usuario en null si no hay sesión', async () => {
    const promesa = auth.asegurarSesion();
    http
      .expectOne(`${API_URL}/auth/yo`)
      .flush({ detail: 'No autenticado' }, { status: 401, statusText: 'Unauthorized' });
    await promesa;
    expect(auth.logueado()).toBe(false);
  });

  it('asegurarSesion consulta al backend una sola vez', async () => {
    const primera = auth.asegurarSesion();
    const segunda = auth.asegurarSesion();
    http.expectOne(`${API_URL}/auth/yo`).flush(USUARIO);
    await Promise.all([primera, segunda]);
    expect(auth.usuario()).toEqual(USUARIO);
  });

  it('varias llamadas a refrescar comparten UNA sola petición', () => {
    const resultados: Usuario[] = [];
    auth.refrescar().subscribe((u) => resultados.push(u));
    auth.refrescar().subscribe((u) => resultados.push(u));

    const peticiones = http.match(`${API_URL}/auth/refresh`);
    expect(peticiones.length).toBe(1);
    peticiones[0].flush(USUARIO);
    expect(resultados).toEqual([USUARIO, USUARIO]);
  });
});
