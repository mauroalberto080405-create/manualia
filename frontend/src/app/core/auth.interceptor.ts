import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, switchMap, throwError } from 'rxjs';

import { AuthService } from './auth.service';
import { API_URL } from './config';

/** En estas rutas un 401 es una respuesta normal: no tiene sentido intentar el refresh. */
const SIN_REFRESH = [
  '/auth/login',
  '/auth/refresh',
  '/auth/registro',
  '/auth/logout',
  '/auth/verificar',
  '/auth/olvide',
  '/auth/restablecer',
];

/**
 * 1. Envía las cookies (withCredentials) SOLO a nuestra API, nunca a otros dominios.
 * 2. Si la API responde 401 (access token vencido), pide un refresh y reintenta UNA vez.
 * 3. Si el refresh también falla, la sesión murió: limpia el estado y manda al login.
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith(API_URL)) return next(req);

  const auth = inject(AuthService);
  const router = inject(Router);
  const peticion = req.clone({ withCredentials: true });
  const ruta = req.url.slice(API_URL.length);

  return next(peticion).pipe(
    catchError((error: unknown) => {
      const es401 = error instanceof HttpErrorResponse && error.status === 401;
      if (!es401 || SIN_REFRESH.some((r) => ruta.startsWith(r))) return throwError(() => error);

      return auth.refrescar().pipe(
        catchError(() => {
          auth.limpiarSesion();
          // /auth/yo se usa para "¿hay sesión?": ahí un 401 no debe redirigir.
          if (!ruta.startsWith('/auth/yo')) {
            void router.navigate(['/login'], { queryParams: { volver: router.url } });
          }
          return throwError(() => error);
        }),
        switchMap(() => next(peticion)),
      );
    }),
  );
};
