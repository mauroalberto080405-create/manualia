import {
  MAX_BYTES_AUDIO,
  formatearDuracion,
  formatearTamano,
  validarArchivoAudio,
  validarDuracion,
} from './audio';

function archivo(nombre: string, bytes: number): File {
  return new File([new Uint8Array(bytes)], nombre);
}

describe('validaciones de audio', () => {
  it('acepta MP3, M4A y WAV', () => {
    expect(validarArchivoAudio(archivo('reunion.mp3', 1000))).toBeNull();
    expect(validarArchivoAudio(archivo('nota de voz.M4A', 1000))).toBeNull();
    expect(validarArchivoAudio(archivo('proceso.wav', 1000))).toBeNull();
  });

  it('rechaza otros formatos, archivos vacíos y de más de 10 MB', () => {
    expect(validarArchivoAudio(archivo('manual.pdf', 1000))).toContain('Formato no soportado');
    expect(validarArchivoAudio(archivo('vacio.mp3', 0))).toContain('vacío');
    expect(validarArchivoAudio(archivo('largo.mp3', MAX_BYTES_AUDIO + 1))).toContain('10 MB');
  });

  it('avisa si el audio dura más de 5 minutos', () => {
    expect(validarDuracion(299)).toBeNull();
    expect(validarDuracion(null)).toBeNull(); // si no se pudo leer, decide el backend
    expect(validarDuracion(301)).toContain('5:01');
  });

  it('formatea duración y tamaño para mostrarlos', () => {
    expect(formatearDuracion(65.4)).toBe('1:05');
    expect(formatearTamano(512 * 1024)).toBe('512 KB');
    expect(formatearTamano(3.25 * 1024 * 1024)).toBe('3.3 MB');
  });
});
