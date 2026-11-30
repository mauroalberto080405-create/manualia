"""Implementación real con Gemini (SDK google-genai): SOP estructurado, respuestas y embeddings."""
import logging
import math
import time
from collections.abc import Sequence

import httpx
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.esquemas import SOP
from app.ia import ErrorIA, FragmentoContexto, RespuestaIA
from app.ia.prompts import (
    INSTRUCCIONES_RESPUESTA,
    INSTRUCCIONES_SOP,
    INSTRUCCIONES_TRANSCRIPCION,
    construir_prompt_respuesta,
    construir_prompt_sop,
)
from app.modelos import DIMENSION_EMBEDDING

log = logging.getLogger("manualia.ia")

# Errores temporales de Google: alta demanda (503) o límite de cuota por minuto (429).
CODIGOS_TEMPORALES = {429, 500, 503}
TIMEOUT_MS = 45_000  # sin timeout, si Google se cuelga la petición espera para siempre
TIMEOUT_AUDIO_MS = 90_000  # transcribir audio tarda bastante más que generar texto
LOTE_EMBEDDINGS = 100  # máximo de textos por llamada a embed_content


class ModeloNoDisponible(Exception):
    """Este modelo está saturado o no respondió a tiempo: probar con el siguiente."""


def _cliente(api_key: str, timeout_ms: int = TIMEOUT_MS) -> genai.Client:
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout_ms))


def es_timeout(error: BaseException) -> bool:
    """True si el error (o su causa) es un timeout de red. Se mira el NOMBRE de la clase porque
    el SDK de Google puede usar su propia copia de httpx ("httpx2"), cuyas excepciones no son
    las de `httpx` aunque se llamen igual."""
    actual: BaseException | None = error
    for _ in range(5):  # sigue la cadena __cause__/__context__ unos pocos niveles
        if actual is None:
            return False
        if isinstance(actual, (httpx.TimeoutException, TimeoutError)) or "Timeout" in type(actual).__name__:
            return True
        actual = actual.__cause__ or actual.__context__
    return False


def _reintentar(funcion, descripcion: str, esperas: Sequence[float]):
    """Ejecuta `funcion` reintentando solo los errores temporales (503/429).
    Un timeout o un 504 no se reintenta: ya esperamos bastante."""
    intentos = len(esperas) + 1
    for intento in range(1, intentos + 1):
        try:
            return funcion()
        except errors.APIError as error:
            if error.code == 504:  # Google agotó el plazo: equivale a nuestro timeout
                raise ModeloNoDisponible(f"{descripcion}: 504, plazo agotado en Google") from error
            if error.code not in CODIGOS_TEMPORALES:
                raise  # error permanente (clave inválida, modelo inexistente…): no insistir
            if intento == intentos:
                raise ModeloNoDisponible(f"{descripcion}: {error.code} tras {intentos} intentos") from error
            espera = esperas[intento - 1]
            log.warning("%s respondió %s (intento %s/%s); reintento en %ss",
                        descripcion, error.code, intento, intentos, espera)
            time.sleep(espera)
        except Exception as error:
            if es_timeout(error):
                raise ModeloNoDisponible(f"{descripcion}: no respondió a tiempo") from error
            raise
    raise AssertionError("inalcanzable")


class _GeneradorJsonGemini:
    """Base común: pide JSON estructurado probando una cadena de modelos de respaldo."""

    TIMEOUT_MS = TIMEOUT_MS

    def __init__(self, api_key: str, modelos: Sequence[str], esperas: Sequence[float] = (1, 3)) -> None:
        if not modelos:
            raise ValueError("Se necesita al menos un modelo de Gemini")
        self._cliente = _cliente(api_key, self.TIMEOUT_MS)
        self._modelos = tuple(modelos)
        self._esperas = esperas  # segundos entre reintentos del MISMO modelo

    def _pedir(self, modelo: str, contenido, config: types.GenerateContentConfig) -> str:
        respuesta = self._cliente.models.generate_content(model=modelo, contents=contenido, config=config)
        return respuesta.text or ""

    def _llamar(self, contenido, config: types.GenerateContentConfig) -> str:
        """Prueba cada modelo de la cadena hasta que uno responda."""
        for modelo in self._modelos:
            try:
                return _reintentar(lambda: self._pedir(modelo, contenido, config), modelo, self._esperas)
            except ModeloNoDisponible as motivo:
                log.warning("Modelo no disponible (%s); paso al siguiente", motivo)
        raise ErrorIA("Todos los modelos de Gemini están saturados")

    def _json_validado(self, contenido: str, instrucciones: str, esquema: type[BaseModel], temperatura: float):
        config = types.GenerateContentConfig(
            system_instruction=instrucciones,
            temperature=temperatura,  # baja: queremos fidelidad al texto, no creatividad
            response_mime_type="application/json",
            response_json_schema=esquema.model_json_schema(),
        )
        try:
            return esquema.model_validate_json(self._llamar(contenido, config))
        except ErrorIA:
            raise
        except ValidationError as error:
            log.warning("Gemini devolvió un JSON que no cumple el esquema: %s", error)
            raise ErrorIA("La IA devolvió una respuesta incompleta") from error
        except Exception as error:  # red, clave inválida, modelo inexistente…
            log.exception("Error llamando a Gemini")
            raise ErrorIA("No se pudo contactar a la IA") from error


class GeneradorSOPGemini(_GeneradorJsonGemini):
    def generar(self, notas: str, area: str | None = None) -> SOP:
        return self._json_validado(construir_prompt_sop(notas, area), INSTRUCCIONES_SOP, SOP, 0.2)


class RespondedorGemini(_GeneradorJsonGemini):
    def responder(self, pregunta: str, fragmentos: list[FragmentoContexto]) -> RespuestaIA:
        prompt = construir_prompt_respuesta(pregunta, fragmentos)
        return self._json_validado(prompt, INSTRUCCIONES_RESPUESTA, RespuestaIA, 0.1)


class TranscriptorGemini(_GeneradorJsonGemini):
    """Gemini entiende audio directamente: el archivo va "en línea" en la misma petición."""

    TIMEOUT_MS = TIMEOUT_AUDIO_MS

    def transcribir(self, audio: bytes, mime: str) -> str:
        contenido = [
            "Transcribe este audio.",
            types.Part.from_bytes(data=audio, mime_type=mime),
        ]
        config = types.GenerateContentConfig(system_instruction=INSTRUCCIONES_TRANSCRIPCION, temperature=0.0)
        try:
            return self._llamar(contenido, config).strip()
        except ErrorIA:
            raise
        except Exception as error:  # red, clave inválida, formato rechazado…
            log.exception("Error transcribiendo con Gemini")
            raise ErrorIA("No se pudo transcribir el audio") from error


def normalizar(vector: Sequence[float]) -> list[float]:
    """Gemini recomienda normalizar cuando se recortan las dimensiones (3072 → 768)."""
    norma = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norma for x in vector]


class EmbeddingsGemini:
    def __init__(self, api_key: str, modelo: str, esperas: Sequence[float] = (1, 3)) -> None:
        self._cliente = _cliente(api_key)
        self._modelo = modelo
        self._esperas = esperas

    def _embeber(self, textos: list[str], tarea: str) -> list[list[float]]:
        config = types.EmbedContentConfig(task_type=tarea, output_dimensionality=DIMENSION_EMBEDDING)
        vectores: list[list[float]] = []
        try:
            for inicio in range(0, len(textos), LOTE_EMBEDDINGS):
                lote = textos[inicio:inicio + LOTE_EMBEDDINGS]
                respuesta = _reintentar(
                    lambda: self._cliente.models.embed_content(model=self._modelo, contents=lote, config=config),
                    self._modelo, self._esperas,
                )
                vectores.extend(normalizar(e.values) for e in respuesta.embeddings)
        except Exception as error:  # incluye errores de red de httpx o httpx2 y APIError de Google
            log.warning("No se pudieron calcular los embeddings: %r", error)
            raise ErrorIA("No se pudieron calcular los embeddings") from error
        if len(vectores) != len(textos) or any(len(v) != DIMENSION_EMBEDDING for v in vectores):
            raise ErrorIA("Gemini devolvió embeddings incompletos")
        return vectores

    def embeber_documentos(self, textos: list[str]) -> list[list[float]]:
        return self._embeber(textos, "RETRIEVAL_DOCUMENT")

    def embeber_consulta(self, texto: str) -> list[float]:
        return self._embeber([texto], "RETRIEVAL_QUERY")[0]
