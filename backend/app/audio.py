"""Validación del audio EN EL SERVIDOR: no se confía en la extensión ni en el Content-Type del navegador."""
import io
from dataclasses import dataclass

from fastapi import HTTPException, status
from mutagen import MutagenError
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4
from mutagen.wave import WAVE

MAX_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_SEGUNDOS = 5 * 60  # 5 minutos

# formato → (tipo MIME que se le envía a Gemini, lector de mutagen para la duración)
FORMATOS = {
    "wav": ("audio/wav", WAVE),
    "mp3": ("audio/mp3", MP3),
    "m4a": ("audio/mp4", MP4),
}


@dataclass(frozen=True)
class AudioValidado:
    formato: str
    mime: str
    segundos: float


def detectar_formato(datos: bytes) -> str | None:
    """Mira los "números mágicos" (primeros bytes) del archivo, no su nombre."""
    if datos[:4] == b"RIFF" and datos[8:12] == b"WAVE":
        return "wav"
    if datos[4:8] == b"ftyp":  # contenedor MP4 (.m4a)
        return "m4a"
    if datos[:3] == b"ID3" or (len(datos) > 1 and datos[0] == 0xFF and (datos[1] & 0xE0) == 0xE0):
        return "mp3"  # etiqueta ID3 o cabecera de frame MPEG
    return None


def validar_audio(datos: bytes) -> AudioValidado:
    if len(datos) > MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "El audio pesa más de 10 MB.")
    if not datos:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "El archivo está vacío.")

    formato = detectar_formato(datos)
    if formato is None:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            "Formato no soportado. Sube un audio MP3, M4A o WAV.")

    mime, lector = FORMATOS[formato]
    try:
        segundos = float(lector(io.BytesIO(datos)).info.length)
    except (MutagenError, ValueError, KeyError, IndexError) as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "No se pudo leer el audio: el archivo parece dañado.") from error

    if segundos <= 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "El audio no tiene duración.")
    if segundos > MAX_SEGUNDOS:
        minutos = segundos / 60
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"El audio dura {minutos:.1f} minutos; el máximo es 5 minutos.")
    return AudioValidado(formato=formato, mime=mime, segundos=segundos)
