from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """Lee la configuración desde variables de entorno / archivo .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    entorno: str = "desarrollo"
    database_url: str = "postgresql+psycopg://manualia:manualia@localhost:5432/manualia"
    frontend_origin: str = "http://localhost:4200"

    # --- Auth ---
    # min_length: si falta o es corto, la app NO arranca (mejor fallar que firmar con "").
    jwt_secret: str = Field(min_length=32)
    access_minutos: int = 15
    refresh_dias: int = 7
    cookie_secure: bool = True
    turnstile_secret: str = ""

    # --- IA ---
    gemini_api_key: str = ""
    gemini_modelo: str = "gemini-2.5-flash"

    # --- Correo (si está vacío, los correos se imprimen en consola) ---
    smtp_usuario: str = ""
    smtp_contrasena_app: str = ""


@lru_cache
def obtener_config() -> Configuracion:
    return Configuracion()
