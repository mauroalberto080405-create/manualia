"""Capa de IA intercambiable: las rutas dependen del Protocol, no de Gemini."""
from functools import lru_cache
from typing import Protocol

from fastapi import HTTPException, status

from app.config import obtener_config
from app.esquemas import SOP


class ErrorIA(Exception):
    """La IA falló o devolvió algo que no cumple el esquema."""


class GeneradorSOP(Protocol):
    def generar(self, notas: str, area: str | None = None) -> SOP: ...


@lru_cache
def _gemini(api_key: str, modelos: tuple[str, ...]) -> GeneradorSOP:
    from app.ia.gemini import GeneradorSOPGemini  # import perezoso: los tests no cargan el SDK

    return GeneradorSOPGemini(api_key, modelos)


def obtener_generador_sop() -> GeneradorSOP:
    """Dependencia de FastAPI: en los tests se reemplaza por GeneradorSOPFalso."""
    cfg = obtener_config()
    if not cfg.gemini_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "La IA no está configurada: falta GEMINI_API_KEY en el .env")
    return _gemini(cfg.gemini_api_key, cfg.lista_modelos_gemini)
