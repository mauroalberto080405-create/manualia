"""Implementación real con Gemini (SDK google-genai) y salida JSON estructurada."""
import logging

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.esquemas import SOP
from app.ia import ErrorIA
from app.ia.prompts import INSTRUCCIONES_SOP, construir_prompt_sop

log = logging.getLogger("manualia.ia")


class GeneradorSOPGemini:
    def __init__(self, api_key: str, modelo: str) -> None:
        self._cliente = genai.Client(api_key=api_key)
        self._modelo = modelo

    def generar(self, notas: str, area: str | None = None) -> SOP:
        try:
            respuesta = self._cliente.models.generate_content(
                model=self._modelo,
                contents=construir_prompt_sop(notas, area),
                config=types.GenerateContentConfig(
                    system_instruction=INSTRUCCIONES_SOP,
                    temperature=0.2,  # baja: queremos fidelidad a las notas, no creatividad
                    response_mime_type="application/json",
                    response_json_schema=SOP.model_json_schema(),
                ),
            )
            return SOP.model_validate_json(respuesta.text or "")
        except ValidationError as error:
            log.warning("Gemini devolvió un SOP que no cumple el esquema: %s", error)
            raise ErrorIA("La IA devolvió un manual incompleto") from error
        except Exception as error:  # red, cuota, clave inválida, etc.
            log.exception("Error llamando a Gemini")
            raise ErrorIA("No se pudo contactar a la IA") from error
