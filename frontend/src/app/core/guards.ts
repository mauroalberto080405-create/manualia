import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { AuthService } from './auth.service';

// Nota: inject() solo funciona ANTES del primer await, por eso se guardan arriba.

export const soloLogueados: CanActivateFn = async (_ruta, estado) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  await auth.asegurarSesion();
  return (
    auth.logueado() || router.createUrlTree(['/login'], { queryParams: { volver: estado.url } })
  );
};

export const soloInvitados: CanActivateFn = async () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  await auth.asegurarSesion();
  return !auth.logueado() || router.createUrlTree(['/manuales']);
};

/** Evita "open redirect": solo se vuelve a rutas internas (no a //sitio-malo.com). */
export function rutaSegura(volver: string | null): string {
  return volver && volver.startsWith('/') && !volver.startsWith('//') ? volver : '/manuales';
}
