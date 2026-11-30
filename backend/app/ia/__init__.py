"""Capa de IA intercambiable: las rutas dependen de Protocols, no de Gemini."""
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from app.config import obtener_config
from app.esquemas import SOP


class ErrorIA(Exception):
    """La IA falló o devolvió algo que no cumple el esquema."""


@dataclass(frozen=True)
class FragmentoContexto:
    """Un trozo de manual que se le entrega a la IA para responder."""

    manual_id: str
    titulo: str
    texto: str


class RespuestaIA(BaseModel):
    """Salida estructurada que se le pide al modelo al responder preguntas."""

    respuesta: str = Field(description="Respuesta en texto plano, basada solo en los fragmentos")
    encontrado: bool = Field(description="false si los fragmentos no responden la pregunta")
    manuales_citados: list[str] = Field(description="manual_id de cada manual usado en la respuesta")


class GeneradorSOP(Protocol):
    def generar(self, notas: str, area: str | None = None) -> SOP: ...


class Embeddings(Protocol):
    def embeber_documentos(self, textos: list[str]) -> list[list[float]]: ...

    def embeber_consulta(self, texto: str) -> list[float]: ...


class Respondedor(Protocol):
    def responder(self, pregunta: str, fragmentos: list[FragmentoContexto]) -> RespuestaIA: ...


class TranscriptorIA(Protocol):
    def transcribir(self, audio: bytes, mime: str) -> str: ...


def _exigir_clave() -> str:
    clave = obtener_config().gemini_api_key
    if not clave:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "La IA no está configurada: falta GEMINI_API_KEY en el .env")
    return clave


# Imports perezosos: los tests no cargan el SDK de Google.

@lru_cache
def _generador(api_key: str, modelos: tuple[str, ...]) -> GeneradorSOP:
    from app.ia.gemini import GeneradorSOPGemini

    return GeneradorSOPGemini(api_key, modelos)


@lru_cache
def _respondedor(api_key: str, modelos: tuple[str, ...]) -> Respondedor:
    from app.ia.gemini import RespondedorGemini

    return RespondedorGemini(api_key, modelos)


@lru_cache
def _transcriptor(api_key: str, modelos: tuple[str, ...]) -> TranscriptorIA:
    from app.ia.gemini import TranscriptorGemini

    return TranscriptorGemini(api_key, modelos)


def obtener_transcriptor() -> TranscriptorIA:
    return _transcriptor(_exigir_clave(), obtener_config().lista_modelos_transcripcion)


@lru_cache
def _embeddings(api_key: str, modelo: str) -> Embeddings:
    from app.ia.gemini import EmbeddingsGemini

    return EmbeddingsGemini(api_key, modelo)


def obtener_generador_sop() -> GeneradorSOP:
    """Dependencia de FastAPI: en los tests se reemplaza por GeneradorSOPFalso."""
    return _generador(_exigir_clave(), obtener_config().lista_modelos_gemini)


def obtener_respondedor() -> Respondedor:
    return _respondedor(_exigir_clave(), obtener_config().lista_modelos_gemini)


def obtener_embeddings() -> Embeddings:
    return _embeddings(_exigir_clave(), obtener_config().gemini_modelo_embeddings)
