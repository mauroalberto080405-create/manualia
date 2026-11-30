import io
import wave

import pytest
from fastapi import HTTPException

from app.audio import MAX_BYTES, detectar_formato, validar_audio
from app.ia import obtener_transcriptor
from app.ia.falsos import TranscriptorFalso
from app.main import app


def wav(segundos: float, muestras_por_segundo: int = 8000) -> bytes:
    """WAV real (silencio, mono, 8 bits) generado en memoria: no hace falta ningún archivo."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(1)
        archivo.setframerate(muestras_por_segundo)
        archivo.writeframes(b"\x80" * int(segundos * muestras_por_segundo))
    return buffer.getvalue()


def subir(cliente, datos: bytes, nombre="proceso.wav", tipo="audio/wav", area="Ventas"):
    return cliente.post(
        "/manuales/desde-audio",
        files={"archivo": (nombre, datos, tipo)},
        data={"area": area} if area else {},
    )


# --- Validación (sin HTTP) ---

def test_detecta_el_formato_por_los_primeros_bytes_no_por_el_nombre():
    assert detectar_formato(wav(1)) == "wav"
    assert detectar_formato(b"ID3\x04\x00" + b"\x00" * 20) == "mp3"
    assert detectar_formato(b"\xff\xfb\x90\x00" + b"\x00" * 20) == "mp3"
    assert detectar_formato(b"\x00\x00\x00\x20ftypM4A " + b"\x00" * 20) == "m4a"
    assert detectar_formato(b"%PDF-1.7 esto no es audio") is None


def test_valida_duracion_de_un_wav():
    audio = validar_audio(wav(3))
    assert audio.formato == "wav"
    assert audio.mime == "audio/wav"
    assert audio.segundos == pytest.approx(3, abs=0.01)


def test_audio_danado():
    falso_wav = b"RIFF\x00\x00\x00\x00WAVE" + b"\x00" * 30  # cabecera correcta, contenido roto
    with pytest.raises(HTTPException) as error:
        validar_audio(falso_wav)
    assert error.value.status_code == 422


# --- Endpoint POST /manuales/desde-audio ---

def test_editor_crea_un_borrador_desde_audio(logueado_como, transcriptor, generador):
    editor = logueado_como()
    respuesta = subir(editor, wav(2))
    assert respuesta.status_code == 201
    manual = respuesta.json()
    assert manual["fuente"] == "audio"
    assert manual["estado"] == "borrador"
    assert manual["titulo"] == "Agendar una visita a un lote"
    assert manual["area"] == "Ventas"
    assert transcriptor.recibidos[0][1] == "audio/wav"  # Gemini recibe el MIME detectado
    assert generador.llamadas == [transcriptor.texto]  # el SOP sale de la transcripción


def test_la_transcripcion_se_guarda(logueado_como, transcriptor, sesion):
    from app.modelos import Manual

    editor = logueado_como()
    manual_id = subir(editor, wav(2)).json()["id"]
    sesion.expire_all()
    assert sesion.get(Manual, manual_id).transcripcion == transcriptor.texto


def test_no_se_confia_en_la_extension(logueado_como, transcriptor):
    editor = logueado_como()
    respuesta = subir(editor, b"%PDF-1.7 no soy audio" * 10, nombre="truco.mp3", tipo="audio/mpeg")
    assert respuesta.status_code == 415
    assert transcriptor.recibidos == []  # ni se llamó a la IA


def test_audio_de_mas_de_10_mb(logueado_como):
    editor = logueado_como()
    assert subir(editor, b"ID3" + b"\x00" * MAX_BYTES).status_code == 413


def test_audio_de_mas_de_5_minutos(logueado_como):
    editor = logueado_como()
    respuesta = subir(editor, wav(5 * 60 + 1, muestras_por_segundo=2000))  # ~600 KB
    assert respuesta.status_code == 422
    assert "5 minutos" in respuesta.json()["detail"]


def test_si_no_se_entiende_el_audio(logueado_como, generador):
    editor = logueado_como()
    app.dependency_overrides[obtener_transcriptor] = lambda: TranscriptorFalso(texto="eh…")
    respuesta = subir(editor, wav(2))
    assert respuesta.status_code == 422
    assert generador.llamadas == []


def test_si_falla_la_transcripcion_responde_502(logueado_como):
    editor = logueado_como()
    app.dependency_overrides[obtener_transcriptor] = lambda: TranscriptorFalso(falla=True)
    assert subir(editor, wav(2)).status_code == 502
    assert editor.get("/manuales").json() == []


def test_area_es_opcional(logueado_como):
    editor = logueado_como()
    respuesta = subir(editor, wav(2), area=None)
    assert respuesta.status_code == 201
    assert respuesta.json()["area"] == "(por confirmar)"


def test_subir_audio_requiere_sesion(cliente):
    assert subir(cliente, wav(1)).status_code == 401
