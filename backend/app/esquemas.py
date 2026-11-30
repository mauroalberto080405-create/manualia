import re
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field


def _validar_contrasena(valor: str) -> str:
    if not re.search(r"[A-Z]", valor):
        raise ValueError("La contraseña debe tener al menos una mayúscula")
    if not re.search(r"\d", valor):
        raise ValueError("La contraseña debe tener al menos un número")
    if len(valor.encode()) > 72:  # bcrypt solo usa los primeros 72 bytes
        raise ValueError("La contraseña es demasiado larga")
    return valor


Contrasena = Annotated[str, Field(min_length=8, max_length=72), AfterValidator(_validar_contrasena)]


# --- Entradas ---

class RegistroIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    email: EmailStr
    contrasena: Contrasena
    turnstile_token: str


class LoginIn(BaseModel):
    email: EmailStr
    contrasena: str = Field(max_length=72)
    turnstile_token: str


class OlvideIn(BaseModel):
    email: EmailStr


class RestablecerIn(BaseModel):
    token: str
    contrasena: Contrasena


# --- Salidas ---

class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    email: str
    rol: str
    verificado: bool


class Mensaje(BaseModel):
    mensaje: str
