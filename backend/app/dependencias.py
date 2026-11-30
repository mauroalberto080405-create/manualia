"""Dependencias de FastAPI para saber quién llama y qué puede hacer."""
import uuid
from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db import obtener_sesion
from app.modelos import Usuario
from app.seguridad import COOKIE_ACCESS, decodificar_access_token

NO_AUTENTICADO = HTTPException(status.HTTP_401_UNAUTHORIZED, "No autenticado")


def obtener_usuario_actual(request: Request, sesion: Session = Depends(obtener_sesion)) -> Usuario:
    token = request.cookies.get(COOKIE_ACCESS)
    if not token:
        raise NO_AUTENTICADO
    try:
        payload = decodificar_access_token(token)
        usuario_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise NO_AUTENTICADO
    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise NO_AUTENTICADO
    return usuario


def requiere_rol(*roles: str) -> Callable[..., Usuario]:
    """Uso: `usuario = Depends(requiere_rol("admin"))`."""

    def dependencia(usuario: Usuario = Depends(obtener_usuario_actual)) -> Usuario:
        if usuario.rol not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso para esta acción")
        return usuario

    return dependencia
