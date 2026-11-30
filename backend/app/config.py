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
    # Separados por coma: si el primero está saturado, se prueba el siguiente.
    gemini_modelos: str = "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.5-flash-lite"
    # Transcribir es mecánico: primero el modelo ligero (rápido y menos saturado), luego los grandes.
    gemini_modelos_transcripcion: str = "gemini-3.5-flash-lite,gemini-3.8-flash,gemini-3.6-flash"

    @property
    def lista_modelos_transcripcion(self) -> tuple[str, ...]:
        return tuple(m.strip() for m in self.gemini_modelos_transcripcion.split(",") if m.strip())

    # Si cambias el modelo de embeddings, hay que reindexar: python -m app.reindexar
    # Ojo: gemini-embedding-2 (multimodal) junta varios textos en UN solo vector; el 001 da uno por texto.
    gemini_modelo_embeddings: str = "gemini-embedding-001"
    # Base de conocimiento: fragmentos más lejanos que esto (distancia coseno) se descartan.
    # Calibrado con gemini-embedding-001: preguntas relacionadas 0.22–0.28, no relacionadas 0.37–0.53.
    rag_distancia_maxima: float = 0.33
    rag_max_fragmentos: int = 5

    @property
    def lista_modelos_gemini(self) -> tuple[str, ...]:
        return tuple(m.strip() for m in self.gemini_modelos.split(",") if m.strip())

    # --- Google Apps Script (publicar en Google Docs + correo al equipo) ---
    apps_script_url: str = ""
    apps_script_secreto: str = ""

    # --- Correo (si está vacío, los correos se imprimen en consola) ---
    smtp_usuario: str = ""
    smtp_contrasena_app: str = ""


@lru_cache
def obtener_config() -> Configuracion:
    return Configuracion()
