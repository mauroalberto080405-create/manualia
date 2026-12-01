"""Fixtures compartidas: BD Postgres de pruebas, correo falso y Turnstile falso."""
import os

# Antes de importar la app: secreto ficticio solo para pruebas (nunca el real).
os.environ["JWT_SECRET"] = "secreto-solo-para-pruebas-0123456789abcdef"
os.environ["COOKIE_SECURE"] = "true"
# Los tests NUNCA deben tocar servicios reales aunque el .env tenga claves:
# sin esto, un test podría crear Docs en Drive, enviar correos o gastar cuota de Gemini.
for variable in ("APPS_SCRIPT_URL", "APPS_SCRIPT_SECRETO", "GEMINI_API_KEY", "SMTP_USUARIO", "SMTP_CONTRASENA_APP"):
    os.environ[variable] = ""
# Valores de desarrollo: la API en la raíz, sin proxy y correos falsos.
os.environ["API_PREFIJO"] = ""
os.environ["IP_DESDE_PROXY"] = "false"
os.environ["CORREO_VIA_APPS_SCRIPT"] = "false"
os.environ.pop("RENDER_EXTERNAL_URL", None)
# Los embeddings falsos (bolsa de palabras) dan distancias más altas que el modelo real.
os.environ["RAG_DISTANCIA_MAXIMA"] = "0.9"

import re  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import URL, make_url  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app import modelos  # noqa: E402,F401
from app.config import obtener_config  # noqa: E402
from app.correo import obtener_enviador  # noqa: E402
from app.db import Base, obtener_sesion  # noqa: E402
from app.ia import (  # noqa: E402
    obtener_embeddings,
    obtener_generador_sop,
    obtener_respondedor,
    obtener_transcriptor,
)
from app.ia.falsos import (  # noqa: E402
    EmbeddingsFalso,
    GeneradorSOPFalso,
    RespondedorFalso,
    TranscriptorFalso,
)
from app.integraciones.apps_script import PublicadorFalso, obtener_publicador  # noqa: E402
from app.modelos import Usuario  # noqa: E402
from app.seguridad import hashear_contrasena  # noqa: E402
from app.limites import bloqueo, limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.seguridad import obtener_verificador_turnstile  # noqa: E402


def _url_pruebas() -> URL:
    if url := os.environ.get("TEST_DATABASE_URL"):
        return make_url(url)
    return make_url(obtener_config().database_url).set(database="manualia_test")


class EnviadorFalso:
    """Guarda los correos en una lista en vez de enviarlos."""

    def __init__(self) -> None:
        self.enviados: list[dict] = []

    def enviar(self, para: str, asunto: str, cuerpo_html: str) -> None:
        self.enviados.append({"para": para, "asunto": asunto, "html": cuerpo_html})

    def ultimo_token(self) -> str:
        coincidencia = re.search(r"token=([\w-]+)", self.enviados[-1]["html"])
        assert coincidencia, "el último correo no tiene enlace con token"
        return coincidencia.group(1)


@pytest.fixture(scope="session")
def motor():
    url = _url_pruebas()
    servidor = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with servidor.connect() as conexion:
        existe = conexion.scalar(text("select 1 from pg_database where datname = :n"), {"n": url.database})
        if not existe:
            conexion.execute(text(f'create database "{url.database}"'))
    servidor.dispose()

    motor = create_engine(url)
    with motor.begin() as conexion:
        conexion.execute(text("create extension if not exists vector"))
    Base.metadata.drop_all(motor)
    Base.metadata.create_all(motor)
    yield motor
    motor.dispose()


@pytest.fixture
def fabrica_sesiones(motor):
    with motor.begin() as conexion:
        conexion.execute(text("truncate fragmentos, manuales, tokens, usuarios restart identity cascade"))
    return sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)


@pytest.fixture
def sesion(fabrica_sesiones):
    with fabrica_sesiones() as s:
        yield s


@pytest.fixture
def correos() -> EnviadorFalso:
    return EnviadorFalso()


@pytest.fixture
def turnstile() -> dict:
    return {"valido": True}


@pytest.fixture
def generador() -> GeneradorSOPFalso:
    return GeneradorSOPFalso()


@pytest.fixture
def publicador() -> PublicadorFalso:
    return PublicadorFalso()


@pytest.fixture
def embeddings() -> EmbeddingsFalso:
    return EmbeddingsFalso()


@pytest.fixture
def respondedor() -> RespondedorFalso:
    return RespondedorFalso()


@pytest.fixture
def transcriptor() -> TranscriptorFalso:
    return TranscriptorFalso()


@pytest.fixture
def cliente(fabrica_sesiones, correos, turnstile, generador, publicador, embeddings, respondedor, transcriptor):
    def sesion_de_prueba():
        with fabrica_sesiones() as s:
            yield s

    app.dependency_overrides[obtener_sesion] = sesion_de_prueba
    app.dependency_overrides[obtener_enviador] = lambda: correos
    app.dependency_overrides[obtener_generador_sop] = lambda: generador
    app.dependency_overrides[obtener_publicador] = lambda: publicador
    app.dependency_overrides[obtener_embeddings] = lambda: embeddings
    app.dependency_overrides[obtener_respondedor] = lambda: respondedor
    app.dependency_overrides[obtener_transcriptor] = lambda: transcriptor
    app.dependency_overrides[obtener_verificador_turnstile] = lambda: (lambda token, ip: turnstile["valido"])
    limiter.reset()
    limiter.enabled = True
    bloqueo.reiniciar()
    # https: las cookies son Secure y el cliente solo las reenvía por https
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


CONTRASENA_PRUEBAS = "Secreta123"


@pytest.fixture
def logueado_como(cliente, fabrica_sesiones):
    """Crea un usuario verificado con ese rol y devuelve un cliente con su sesión iniciada.
    Cada cliente tiene su propio frasco de cookies: sirve para simular varios usuarios."""

    def _crear(email: str = "editor@ejemplo.com", rol: str = "editor") -> TestClient:
        with fabrica_sesiones() as s:
            s.add(Usuario(nombre=email.split("@")[0], email=email, rol=rol, verificado=True,
                          hash_contrasena=hashear_contrasena(CONTRASENA_PRUEBAS)))
            s.commit()
        otro = TestClient(app, base_url="https://testserver")
        respuesta = otro.post("/auth/login", json={
            "email": email, "contrasena": CONTRASENA_PRUEBAS, "turnstile_token": "x"})
        assert respuesta.status_code == 200
        return otro

    return _crear
