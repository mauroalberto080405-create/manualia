import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, finalize, firstValueFrom, shareReplay, tap } from 'rxjs';

import { API_URL } from './config';
import { Mensaje, Usuario } from './modelos';

export interface DatosLogin {
  email: string;
  contrasena: string;
  turnstile_token: string;
}

export interface DatosRegistro extends DatosLogin {
  nombre: string;
}

/**
 * Estado de la sesión. Los tokens viven en cookies HttpOnly: este servicio
 * NUNCA los ve (JavaScript no puede leerlos). Solo guarda quién es el usuario.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly url = `${API_URL}/auth`;

  private readonly _usuario = signal<Usuario | null>(null);
  readonly usuario = this._usuario.asReadonly();
  readonly logueado = computed(() => this._usuario() !== null);
  readonly esAdmin = computed(() => this._usuario()?.rol === 'admin');

  private sesionCargada: Promise<void> | null = null;
  private refrescoEnCurso: Observable<Usuario> | null = null;

  /** Pregunta al backend "¿quién soy?" una sola vez (al entrar a la app). */
  asegurarSesion(): Promise<void> {
    this.sesionCargada ??= firstValueFrom(this.http.get<Usuario>(`${this.url}/yo`))
      .then((usuario) => this._usuario.set(usuario))
      .catch(() => this._usuario.set(null));
    return this.sesionCargada;
  }

  login(datos: DatosLogin): Observable<Usuario> {
    return this.http.post<Usuario>(`${this.url}/login`, datos).pipe(tap((u) => this.establecer(u)));
  }

  registro(datos: DatosRegistro): Observable<Mensaje> {
    return this.http.post<Mensaje>(`${this.url}/registro`, datos);
  }

  verificar(token: string): Observable<Mensaje> {
    return this.http.get<Mensaje>(`${this.url}/verificar`, { params: { token } });
  }

  olvide(email: string): Observable<Mensaje> {
    return this.http.post<Mensaje>(`${this.url}/olvide`, { email });
  }

  restablecer(token: string, contrasena: string): Observable<Mensaje> {
    return this.http.post<Mensaje>(`${this.url}/restablecer`, { token, contrasena });
  }

  logout(): Observable<Mensaje> {
    // finalize: aunque el servidor falle, en el navegador la sesión se cierra igual.
    return this.http
      .post<Mensaje>(`${this.url}/logout`, {})
      .pipe(finalize(() => this.limpiarSesion()));
  }

  /** Si varias peticiones reciben 401 a la vez, todas comparten UN solo refresh. */
  refrescar(): Observable<Usuario> {
    this.refrescoEnCurso ??= this.http.post<Usuario>(`${this.url}/refresh`, {}).pipe(
      tap((usuario) => this._usuario.set(usuario)),
      finalize(() => (this.refrescoEnCurso = null)),
      shareReplay({ bufferSize: 1, refCount: false }),
    );
    return this.refrescoEnCurso;
  }

  limpiarSesion(): void {
    this._usuario.set(null);
    this.sesionCargada = Promise.resolve();
  }

  private establecer(usuario: Usuario): void {
    this._usuario.set(usuario);
    this.sesionCargada = Promise.resolve();
  }
}
