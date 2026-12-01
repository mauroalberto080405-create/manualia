"""Envío de correos: SMTP de Gmail en producción, consola en desarrollo, falso en los tests."""
import html
import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

import httpx

from app.config import obtener_config

log = logging.getLogger("manualia.correo")


class EnviadorCorreo(Protocol):
    def enviar(self, para: str, asunto: str, cuerpo_html: str) -> None: ...


class EnviadorSMTP:
    """Gmail con contraseña de aplicación (no la contraseña normal de la cuenta)."""

    def __init__(self, usuario: str, contrasena_app: str) -> None:
        self.usuario = usuario
        self.contrasena_app = contrasena_app

    def enviar(self, para: str, asunto: str, cuerpo_html: str) -> None:
        mensaje = EmailMessage()
        mensaje["From"] = f"ManualIA <{self.usuario}>"
        mensaje["To"] = para
        mensaje["Subject"] = asunto
        mensaje.set_content("Abre este correo en un cliente compatible con HTML.")
        mensaje.add_alternative(cuerpo_html, subtype="html")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(self.usuario, self.contrasena_app)
            smtp.send_message(mensaje)


class EnviadorAppsScript:
    """Envía el correo con MailApp a través de la Web App de Apps Script (acción "correo").

    Se usa donde el SMTP está bloqueado (Render gratis). Corre en segundo plano
    (BackgroundTasks): si falla, se registra en los logs y el usuario puede reintentar.
    """

    def __init__(self, url: str, secreto: str, cliente: httpx.Client | None = None) -> None:
        self._url = url
        self._secreto = secreto
        self._cliente = cliente or httpx.Client(timeout=30, follow_redirects=True)

    def enviar(self, para: str, asunto: str, cuerpo_html: str) -> None:
        cuerpo = {"secreto": self._secreto, "accion": "correo", "para": para, "asunto": asunto, "html": cuerpo_html}
        try:
            respuesta = self._cliente.post(self._url, json=cuerpo)
            datos = respuesta.json()
        except (httpx.HTTPError, ValueError):
            log.exception("No se pudo enviar el correo a través de Apps Script")
            return
        if not datos.get("ok"):
            log.error("Apps Script no envió el correo: %s", datos.get("error"))


class EnviadorConsola:
    """Solo para desarrollo: muestra el correo (y su enlace) en los logs de la API."""

    def enviar(self, para: str, asunto: str, cuerpo_html: str) -> None:
        log.warning("[correo de desarrollo] Para: %s | Asunto: %s\n%s", para, asunto, cuerpo_html)


def obtener_enviador() -> EnviadorCorreo:
    cfg = obtener_config()
    if cfg.smtp_usuario and cfg.smtp_contrasena_app:
        return EnviadorSMTP(cfg.smtp_usuario, cfg.smtp_contrasena_app)
    if cfg.correo_via_apps_script and cfg.apps_script_url and cfg.apps_script_secreto:
        return EnviadorAppsScript(cfg.apps_script_url, cfg.apps_script_secreto)
    return EnviadorConsola()


# --- Plantillas HTML ---

def _plantilla(titulo: str, parrafo: str, texto_boton: str | None = None, enlace: str | None = None) -> str:
    boton = ""
    if texto_boton and enlace:
        boton = (
            f'<p><a href="{html.escape(enlace)}" style="display:inline-block;padding:12px 20px;'
            f'background:#4F46E5;color:#fff;border-radius:8px;text-decoration:none">'
            f"{html.escape(texto_boton)}</a></p>"
            f'<p style="font-size:12px;color:#64748b">Si el botón no funciona, copia este enlace:<br>'
            f"{html.escape(enlace)}</p>"
        )
    return (
        '<div style="font-family:Inter,Arial,sans-serif;max-width:480px;margin:auto;color:#0F172A">'
        f'<h2 style="color:#4F46E5">{html.escape(titulo)}</h2>'
        f"<p>{parrafo}</p>{boton}"
        '<p style="font-size:12px;color:#64748b">ManualIA · Inmobiliaria Valle Verde (demo)</p></div>'
    )


def correo_verificacion(nombre: str, enlace: str) -> tuple[str, str]:
    parrafo = f"Hola {html.escape(nombre)}, confirma tu correo para activar tu cuenta. El enlace vence en 24 horas."
    return "Confirma tu correo · ManualIA", _plantilla("Confirma tu correo", parrafo, "Confirmar correo", enlace)


def correo_recuperacion(nombre: str, enlace: str) -> tuple[str, str]:
    parrafo = (
        f"Hola {html.escape(nombre)}, recibimos una solicitud para restablecer tu contraseña. "
        "El enlace vence en 30 minutos. Si no fuiste tú, ignora este correo."
    )
    return "Restablece tu contraseña · ManualIA", _plantilla(
        "Restablecer contraseña", parrafo, "Elegir nueva contraseña", enlace
    )


def correo_contrasena_cambiada(nombre: str) -> tuple[str, str]:
    parrafo = (
        f"Hola {html.escape(nombre)}, tu contraseña fue cambiada y cerramos tus sesiones abiertas. "
        "Si no fuiste tú, contacta al administrador de inmediato."
    )
    return "Tu contraseña fue cambiada · ManualIA", _plantilla("Contraseña cambiada", parrafo)
