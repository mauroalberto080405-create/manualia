"""Implementación real con Gemini (SDK google-genai) y salida JSON estructurada."""
import logging
import time
from collections.abc import Sequence

import httpx
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.esquemas import SOP
from app.ia import ErrorIA
from app.ia.prompts import INSTRUCCIONES_SOP, construir_prompt_sop

log = logging.getLogger("manualia.ia")

# Errores temporales de Google: alta demanda (503) o límite de cuota por minuto (429).
CODIGOS_TEMPORALES = {429, 500, 503}
TIMEOUT_MS = 45_000  # sin timeout, si Google se cuelga la petición espera para siempre


class ModeloNoDisponible(Exception):
    """Este modelo está saturado o no respondió a tiempo: probar con el siguiente."""


class GeneradorSOPGemini:
    def __init__(self, api_key: str, modelos: Sequence[str], esperas: Sequence[float] = (1, 3)) -> None:
        if not modelos:
            raise ValueError("Se necesita al menos un modelo de Gemini")
        self._cliente = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
        self._modelos = tuple(modelos)
        self._esperas = esperas  # segundos entre reintentos del MISMO modelo

    def _pedir(self, modelo: str, notas: str, area: str | None) -> str:
        respuesta = self._cliente.models.generate_content(
            model=modelo,
            contents=construir_prompt_sop(notas, area),
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCCIONES_SOP,
                temperature=0.2,  # baja: queremos fidelidad a las notas, no creatividad
                response_mime_type="application/json",
                response_json_schema=SOP.model_json_schema(),
            ),
        )
        return respuesta.text or ""

    def _con_reintentos(self, modelo: str, notas: str, area: str | None) -> str:
        """Reintenta los 503/429 (suelen ser picos de segundos). Un timeout no se reintenta:
        ya esperamos bastante, mejor pasar al siguiente modelo."""
        intentos = len(self._esperas) + 1
        for intento in range(1, intentos + 1):
            try:
                return self._pedir(modelo, notas, area)
            except httpx.TimeoutException as error:
                raise ModeloNoDisponible(f"{modelo}: sin respuesta en {TIMEOUT_MS // 1000}s") from error
            except errors.APIError as error:
                if error.code == 504:  # Google agotó el plazo: equivale a nuestro timeout
                    raise ModeloNoDisponible(f"{modelo}: 504, plazo agotado en Google") from error
                if error.code not in CODIGOS_TEMPORALES:
                    raise  # error permanente (clave inválida, modelo inexistente…): no insistir
                if intento == intentos:
                    raise ModeloNoDisponible(f"{modelo}: {error.code} tras {intentos} intentos") from error
                espera = self._esperas[intento - 1]
                log.warning("%s respondió %s (intento %s/%s); reintento en %ss",
                            modelo, error.code, intento, intentos, espera)
                time.sleep(espera)
        raise AssertionError("inalcanzable")

    def _llamar(self, notas: str, area: str | None) -> str:
        """Prueba cada modelo de la cadena hasta que uno responda."""
        for modelo in self._modelos:
            try:
                return self._con_reintentos(modelo, notas, area)
            except ModeloNoDisponible as motivo:
                log.warning("Modelo no disponible (%s); paso al siguiente", motivo)
        raise ErrorIA("Todos los modelos de Gemini están saturados")

    def generar(self, notas: str, area: str | None = None) -> SOP:
        try:
            return SOP.model_validate_json(self._llamar(notas, area))
        except ErrorIA:
            raise
        except ValidationError as error:
            log.warning("Gemini devolvió un SOP que no cumple el esquema: %s", error)
            raise ErrorIA("La IA devolvió un manual incompleto") from error
        except Exception as error:  # red, clave inválida, modelo inexistente…
            log.exception("Error llamando a Gemini")
            raise ErrorIA("No se pudo contactar a la IA") from error
