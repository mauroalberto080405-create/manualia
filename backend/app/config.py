from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """Lee la configuración desde variables de entorno / archivo .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    entorno: str = "desarrollo"
    database_url: str = "postgresql+psycopg://manualia:manualia@localhost:5432/manualia"
    frontend_origin: str = "http://localhost:4200"


@lru_cache
def obtener_config() -> Configuracion:
    return Configuracion()
