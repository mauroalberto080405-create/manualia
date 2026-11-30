/**
 * Validaciones del audio EN EL NAVEGADOR. Son solo para avisar rápido al usuario:
 * el backend vuelve a validar todo (formato real por sus bytes, tamaño y duración).
 */

export const MAX_BYTES_AUDIO = 10 * 1024 * 1024; // 10 MB
export const MAX_SEGUNDOS_AUDIO = 5 * 60; // 5 minutos
const EXTENSIONES = ['mp3', 'm4a', 'wav'];

export function validarArchivoAudio(archivo: File): string | null {
  const extension = archivo.name.split('.').pop()?.toLowerCase() ?? '';
  if (!EXTENSIONES.includes(extension))
    return 'Formato no soportado. Sube un audio MP3, M4A o WAV.';
  if (archivo.size === 0) return 'El archivo está vacío.';
  if (archivo.size > MAX_BYTES_AUDIO) {
    return `El audio pesa ${(archivo.size / 1024 / 1024).toFixed(1)} MB; el máximo es 10 MB.`;
  }
  return null;
}

export function validarDuracion(segundos: number | null): string | null {
  if (segundos !== null && segundos > MAX_SEGUNDOS_AUDIO) {
    return `El audio dura ${formatearDuracion(segundos)}; el máximo es 5 minutos.`;
  }
  return null;
}

export function formatearDuracion(segundos: number): string {
  const total = Math.round(segundos);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
}

export function formatearTamano(bytes: number): string {
  return bytes < 1024 * 1024
    ? `${Math.round(bytes / 1024)} KB`
    : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

/** Lee la duración con el reproductor del navegador (sin subir nada). null si no se puede. */
export function leerDuracion(archivo: File): Promise<number | null> {
  return new Promise((resolver) => {
    const url = URL.createObjectURL(archivo);
    const audio = new Audio();
    const terminar = (valor: number | null) => {
      URL.revokeObjectURL(url);
      resolver(valor);
    };
    audio.preload = 'metadata';
    audio.onloadedmetadata = () =>
      terminar(Number.isFinite(audio.duration) ? audio.duration : null);
    audio.onerror = () => terminar(null);
    audio.src = url;
  });
}
