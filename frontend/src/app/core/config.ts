import { isDevMode } from '@angular/core';

/**
 * URL del backend FastAPI.
 * - Desarrollo (`npm start`): la API corre aparte en el puerto 8000.
 * - Producción (`ng build`): Angular y la API se sirven desde el mismo dominio y la API vive en
 *   /api. Al ser el mismo sitio, las cookies SameSite=Strict funcionan sin CORS.
 */
export const API_URL = isDevMode() ? 'http://localhost:8000' : '/api';

/**
 * Site key PÚBLICA de Turnstile (va en el navegador, no es secreta).
 * Esta es la clave de PRUEBA oficial de Cloudflare: siempre aprueba.
 * En producción el Dockerfile la reemplaza si se define TURNSTILE_SITE_KEY.
 */
export const TURNSTILE_SITE_KEY = '1x00000000000000000000AA';
