"""Primitivas de seguridad: contraseñas, tokens de un solo uso, JWT, cookies y Turnstile."""
import hashlib
import secrets
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

import bcrypt
import httpx
import jwt
from fastapi import Response

from app.config import obtener_config

COOKIE_ACCESS = "access_token"
COOKIE_REFRESH = "refresh_token"
ALGORITMO_JWT = "HS256"
URL_TURNSTILE = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def ahora() -> datetime:
    return datetime.now(timezone.utc)


# --- Contraseñas (bcrypt: lento a propósito y con sal incluida) ---

def hashear_contrasena(contrasena: str) -> str:
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()


def verificar_contrasena(contrasena: str, hash_contrasena: str) -> bool:
    return bcrypt.checkpw(contrasena.encode(), hash_contrasena.encode())


# Se usa cuando el email no existe, para que el login tarde lo mismo
# y no se pueda adivinar qué correos están registrados midiendo el tiempo.
HASH_FICTICIO = hashear_contrasena("contrasena-ficticia-para-igualar-tiempos")


# --- Tokens de un solo uso (verificación, recuperación, refresh) ---

def hashear_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def crear_token() -> tuple[str, str]:
    """Devuelve (token, hash). El token va al usuario; a la BD solo va el hash."""
    token = secrets.token_urlsafe(32)
    return token, hashear_token(token)


def vence_en(*, minutos: int = 0, dias: int = 0) -> datetime:
    return ahora() + timedelta(minutes=minutos, days=dias)


# --- JWT de acceso (corto: 15 min) ---

def crear_access_token(usuario_id: uuid.UUID, rol: str) -> str:
    cfg = obtener_config()
    momento = ahora()
    payload = {
        "sub": str(usuario_id),
        "rol": rol,
        "tipo": "access",
        "iat": momento,
        "exp": momento + timedelta(minutes=cfg.access_minutos),
    }
    return jwt.encode(payload, cfg.jwt_secret, algorithm=ALGORITMO_JWT)


def decodificar_access_token(token: str) -> dict:
    """Lanza jwt.InvalidTokenError si la firma, el vencimiento o el tipo no son válidos."""
    payload = jwt.decode(token, obtener_config().jwt_secret, algorithms=[ALGORITMO_JWT])
    if payload.get("tipo") != "access":
        raise jwt.InvalidTokenError("tipo de token incorrecto")
    return payload


# --- Cookies HttpOnly ---

def ruta_cookie_refresh() -> str:
    """El refresh solo viaja a los endpoints de auth ("/api/auth" en producción)."""
    return f"{obtener_config().api_prefijo}/auth"


def poner_cookies(response: Response, access: str, refresh: str) -> None:
    cfg = obtener_config()
    comunes = {"httponly": True, "secure": cfg.cookie_secure, "samesite": "strict"}
    response.set_cookie(COOKIE_ACCESS, access, max_age=cfg.access_minutos * 60, path="/", **comunes)
    response.set_cookie(
        COOKIE_REFRESH, refresh, max_age=cfg.refresh_dias * 86400, path=ruta_cookie_refresh(), **comunes
    )


def borrar_cookies(response: Response) -> None:
    cfg = obtener_config()
    comunes = {"httponly": True, "secure": cfg.cookie_secure, "samesite": "strict"}
    response.delete_cookie(COOKIE_ACCESS, path="/", **comunes)
    response.delete_cookie(COOKIE_REFRESH, path=ruta_cookie_refresh(), **comunes)


# --- Cloudflare Turnstile (verificado SIEMPRE en el servidor) ---

VerificadorTurnstile = Callable[[str, str], bool]


def verificar_turnstile(token: str, ip: str) -> bool:
    try:
        respuesta = httpx.post(
            URL_TURNSTILE,
            data={"secret": obtener_config().turnstile_secret, "response": token, "remoteip": ip},
            timeout=5,
        )
        return respuesta.json().get("success") is True
    except (httpx.HTTPError, ValueError):
        return False  # si Cloudflare no responde, no dejamos pasar


def obtener_verificador_turnstile() -> VerificadorTurnstile:
    """Dependencia de FastAPI: en los tests se reemplaza por uno falso."""
    return verificar_turnstile
