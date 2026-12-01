import { isDevMode } from '@angular/core';

/**
 * URL del backend FastAPI.
 * - Desarrollo (`npm start`): la API corre aparte en el puerto 8000.
 * - Producción (`ng build`): Angular y la API se sirven desde el mismo dominio y la API vive en
 *   /api. Al ser el mismo sitio, las cookies SameSite=Strict funcionan sin CORS.
 */
export const API_URL = isDevMode() ? 'http://localhost:8000' : '/api';

/**
 * Site key PÚBLICA de Cloudflare Turnstile (va en el navegador, no es secreta).
 * - Desarrollo: la clave de PRUEBA oficial de Cloudflare (siempre aprueba, funciona en localhost).
 * - Producción: la del widget "ManualIA", válida solo para manualia.onrender.com.
 *   Su pareja secreta (TURNSTILE_SECRET) vive en el panel de Render, nunca en el repo.
 */
export const TURNSTILE_SITE_KEY = isDevMode() ? '1x00000000000000000000AA' : '0x4AAAAAAGbfeRs5iU488CbC';
