"""Publicación en Google Docs a través de una Web App de Google Apps Script.

Igual que la IA: las rutas dependen del Protocol `PublicadorDocs`, no de Apps Script.
En los tests se usa `PublicadorFalso` (sin red, sin Google).
"""
import logging
import re
from dataclasses import dataclass
from typing import Protocol

import httpx
from fastapi import HTTPException, status

from app.config import obtener_config
from app.esquemas import SOP

log = logging.getLogger("manualia.apps_script")

# Crear el Doc, darle formato, compartirlo y enviar el correo puede tardar varios segundos.
TIMEOUT_SEGUNDOS = 90
# Google usa dos formas: /document/d/ID/edit y /open?id=ID (la que devuelve doc.getUrl()).
PATRON_DOC_ID = re.compile(r"(?:/document/d/|[?&]id=)([\w-]+)")
PATRON_ID_VALIDO = re.compile(r"^[\w-]+$")


class ErrorPublicacion(Exception):
    """Apps Script no respondió o respondió con un error."""


@dataclass(frozen=True)
class DocPublicado:
    url: str
    doc_id: str


class PublicadorDocs(Protocol):
    def publicar(self, sop: SOP, doc_id: str | None = None) -> DocPublicado: ...


def extraer_doc_id(url: str | None) -> str | None:
    """Saca el ID del Doc de cualquiera de sus URLs (para actualizar el mismo Doc y no duplicarlo)."""
    if not url:
        return None
    coincidencia = PATRON_DOC_ID.search(url)
    return coincidencia.group(1) if coincidencia else None


class PublicadorAppsScript:
    def __init__(self, url: str, secreto: str, cliente: httpx.Client | None = None) -> None:
        self._url = url
        self._secreto = secreto
        # follow_redirects: Apps Script responde con un 302 hacia script.googleusercontent.com
        self._cliente = cliente or httpx.Client(timeout=TIMEOUT_SEGUNDOS, follow_redirects=True)

    def publicar(self, sop: SOP, doc_id: str | None = None) -> DocPublicado:
        cuerpo = {"secreto": self._secreto, "sop": sop.model_dump(mode="json"), "doc_id": doc_id}
        try:
            respuesta = self._cliente.post(self._url, json=cuerpo)
        except httpx.TimeoutException as error:
            raise ErrorPublicacion("Apps Script tardó demasiado en responder") from error
        except httpx.HTTPError as error:
            raise ErrorPublicacion("No se pudo contactar a Google Apps Script") from error

        if respuesta.status_code != 200:
            raise ErrorPublicacion(f"Apps Script respondió con el código {respuesta.status_code}")
        try:
            datos = respuesta.json()
        except ValueError as error:
            # Suele pasar si la Web App no está publicada con acceso "Cualquier persona":
            # Google devuelve su página HTML de inicio de sesión.
            raise ErrorPublicacion(
                "Apps Script no devolvió JSON. Revisa que la Web App esté implementada con acceso 'Cualquier persona'."
            ) from error

        if not datos.get("ok"):
            raise ErrorPublicacion(str(datos.get("error") or "Apps Script devolvió un error sin detalle"))

        url, nuevo_id = datos.get("url"), str(datos.get("id") or "")
        if not isinstance(url, str) or not url.startswith("https://docs.google.com/") or not PATRON_ID_VALIDO.match(nuevo_id):
            raise ErrorPublicacion("Apps Script devolvió una respuesta incompleta")
        # Se guarda siempre la URL estándar, sin importar la forma que devuelva Google.
        return DocPublicado(url=f"https://docs.google.com/document/d/{nuevo_id}/edit", doc_id=nuevo_id)


def obtener_publicador() -> PublicadorDocs:
    """Dependencia de FastAPI: en los tests se reemplaza por PublicadorFalso."""
    cfg = obtener_config()
    if not cfg.apps_script_url or not cfg.apps_script_secreto:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "La publicación no está configurada: faltan APPS_SCRIPT_URL y APPS_SCRIPT_SECRETO en el .env",
        )
    return PublicadorAppsScript(cfg.apps_script_url, cfg.apps_script_secreto)


class PublicadorFalso:
    """Para los tests: guarda lo que recibe y devuelve una URL de Google Docs inventada."""

    def __init__(self, falla: bool = False) -> None:
        self.llamadas: list[tuple[SOP, str | None]] = []
        self.falla = falla

    def publicar(self, sop: SOP, doc_id: str | None = None) -> DocPublicado:
        if self.falla:
            raise ErrorPublicacion("falla simulada de Apps Script")
        self.llamadas.append((sop, doc_id))
        nuevo_id = doc_id or f"doc-falso-{len(self.llamadas)}"
        return DocPublicado(url=f"https://docs.google.com/document/d/{nuevo_id}/edit", doc_id=nuevo_id)
