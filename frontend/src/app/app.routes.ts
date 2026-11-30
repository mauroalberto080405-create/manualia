import { Routes } from '@angular/router';

import { soloInvitados, soloLogueados } from './core/guards';

// loadComponent: cada pantalla se descarga solo cuando se visita (lazy loading).
export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'manuales' },

  // Públicas
  {
    path: 'login',
    canActivate: [soloInvitados],
    title: 'Iniciar sesión · ManualIA',
    loadComponent: () => import('./paginas/auth/login').then((m) => m.Login),
  },
  {
    path: 'registro',
    canActivate: [soloInvitados],
    title: 'Crear cuenta · ManualIA',
    loadComponent: () => import('./paginas/auth/registro').then((m) => m.Registro),
  },
  {
    path: 'olvide',
    canActivate: [soloInvitados],
    title: 'Recuperar contraseña · ManualIA',
    loadComponent: () => import('./paginas/auth/olvide').then((m) => m.Olvide),
  },
  {
    path: 'verificar',
    title: 'Verificar correo · ManualIA',
    loadComponent: () => import('./paginas/auth/verificar').then((m) => m.Verificar),
  },
  {
    path: 'restablecer',
    title: 'Nueva contraseña · ManualIA',
    loadComponent: () => import('./paginas/auth/restablecer').then((m) => m.Restablecer),
  },

  // Privadas (dentro del marco con la barra superior)
  {
    path: '',
    canActivate: [soloLogueados],
    loadComponent: () => import('./layout/shell').then((m) => m.Shell),
    children: [
      {
        path: 'manuales',
        title: 'Manuales · ManualIA',
        loadComponent: () => import('./paginas/manuales/lista').then((m) => m.ListaManuales),
      },
      {
        path: 'manuales/nuevo',
        title: 'Nuevo manual · ManualIA',
        loadComponent: () => import('./paginas/manuales/nuevo').then((m) => m.NuevoManual),
      },
      {
        path: 'manuales/:id',
        title: 'Manual · ManualIA',
        loadComponent: () => import('./paginas/manuales/detalle').then((m) => m.DetalleManual),
      },
      {
        path: 'manuales/:id/editar',
        title: 'Editar manual · ManualIA',
        loadComponent: () => import('./paginas/manuales/editar').then((m) => m.EditarManual),
      },
      {
        path: 'preguntar',
        title: 'Preguntar · ManualIA',
        loadComponent: () => import('./paginas/preguntar/preguntar').then((m) => m.Preguntar),
      },
    ],
  },

  { path: '**', redirectTo: 'manuales' },
];
