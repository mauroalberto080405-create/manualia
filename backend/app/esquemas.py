import re
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, model_validator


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


# --- SOP (salida estructurada de la IA y contenido editable del manual) ---

POR_CONFIRMAR = "(por confirmar)"


class Paso(BaseModel):
    numero: int = Field(description="Número de orden del paso, empezando en 1")
    accion: str = Field(min_length=1, description="Qué hacer, en infinitivo y breve")
    detalle: str = Field(description="Cómo hacerlo, con el detalle necesario para alguien nuevo")
    responsable: str = Field(description="Rol que ejecuta el paso")


class PreguntaFrecuente(BaseModel):
    pregunta: str
    respuesta: str


class SOP(BaseModel):
    titulo: str = Field(min_length=3, max_length=150, description="Nombre del procedimiento")
    area: str = Field(min_length=1, max_length=60, description="Ventas, Administración, Operaciones…")
    objetivo: str = Field(min_length=1, description="Para qué sirve, en una oración")
    alcance: str = Field(description="Quién lo usa y cuándo")
    responsables: list[str]
    requisitos_previos: list[str]
    pasos: list[Paso] = Field(min_length=1)
    advertencias: list[str]
    tiempo_estimado_min: int | None = Field(description="Minutos aproximados; null si no se sabe")
    preguntas_frecuentes: list[PreguntaFrecuente]

    @model_validator(mode="after")
    def numerar_pasos(self) -> "SOP":
        # La IA (o el editor al reordenar) puede dejar números saltados: los normalizamos.
        for indice, paso in enumerate(self.pasos, start=1):
            paso.numero = indice
        return self


# --- Manuales ---

class ManualDesdeTextoIn(BaseModel):
    notas: str = Field(min_length=30, max_length=20_000)
    area: str | None = Field(default=None, max_length=60)


class ManualResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    titulo: str
    area: str
    objetivo: str
    estado: Literal["borrador", "publicado"]
    fuente: Literal["audio", "texto"]
    autor_id: uuid.UUID | None
    actualizado_en: datetime


class PreguntaIn(BaseModel):
    pregunta: str = Field(min_length=3, max_length=500)


class Cita(BaseModel):
    id: uuid.UUID
    titulo: str


class RespuestaOut(BaseModel):
    respuesta: str
    encontrado: bool
    citas: list[Cita]


class ManualOut(ManualResumen):
    contenido: SOP
    url_google_doc: str | None
    creado_en: datetime
