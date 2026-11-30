import { HttpErrorResponse } from '@angular/common/http';

const POR_DEFECTO = 'Ocurrió un error inesperado. Intenta de nuevo.';

/** Convierte cualquier error HTTP de FastAPI en un mensaje legible para el usuario. */
export function mensajeDeError(error: unknown, porDefecto = POR_DEFECTO): string {
  if (!(error instanceof HttpErrorResponse)) return porDefecto;
  if (error.status === 0) return 'No se pudo conectar con el servidor. ¿Está corriendo la API?';

  const detalle = error.error?.detail;
  if (typeof detalle === 'string') return detalle;
  // Errores 422 de Pydantic: lista de { loc, msg }
  if (Array.isArray(detalle) && detalle.length > 0) {
    return String(detalle[0]?.msg ?? porDefecto).replace(/^Value error, /, '');
  }
  if (error.status === 429) return 'Demasiados intentos. Espera un minuto y vuelve a probar.';
  return porDefecto;
}
