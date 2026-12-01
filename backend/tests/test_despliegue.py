"""Configuración de producción: un solo servicio (Angular + API en /api) detrás del proxy de Render."""
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.config import Configuracion, obtener_config
from app.correo import EnviadorAppsScript, EnviadorConsola, obtener_enviador
from app.limites import ip_cliente
from app.seguridad import ruta_cookie_refresh

SECRETO = "secreto-solo-para-pruebas-0123456789abcdef"


@pytest.fixture
def config_con(monkeypatch):
    """Cambia variables de entorno y recarga la configuración (y la deja como estaba al final)."""

    def aplicar(**variables: str) -> Configuracion:
        for nombre, valor in variables.items():
            monkeypatch.setenv(nombre, valor)
        obtener_config.cache_clear()
        return obtener_config()

    yield aplicar
    monkeypatch.undo()
    obtener_config.cache_clear()


# --- Configuración ---

@pytest.mark.parametrize("url", ["postgresql://u:p@host/db?sslmode=require", "postgres://u:p@host/db?sslmode=require"])
def test_url_de_neon_usa_el_driver_psycopg(url):
    cfg = Configuracion(jwt_secret=SECRETO, database_url=url)
    assert cfg.database_url == "postgresql+psycopg://u:p@host/db?sslmode=require"


def test_url_con_espacios_se_limpia():
    cfg = Configuracion(jwt_secret=SECRETO, database_url="  postgresql://u:p@host/db \n")
    assert cfg.database_url == "postgresql+psycopg://u:p@host/db"


def test_url_con_driver_no_se_toca():
    url = "postgresql+psycopg://u:p@db:5432/manualia"
    assert Configuracion(jwt_secret=SECRETO, database_url=url).database_url == url


def test_origen_del_frontend_sale_de_render_si_no_se_define(config_con, monkeypatch):
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    monkeypatch.chdir(Path(__file__).parent)  # sin .env que defina FRONTEND_ORIGIN
    cfg = config_con(RENDER_EXTERNAL_URL="https://manualia.onrender.com")
    assert cfg.frontend_origin == "https://manualia.onrender.com"


def test_frontend_origin_explicito_gana(config_con):
    cfg = config_con(FRONTEND_ORIGIN="https://midominio.com", RENDER_EXTERNAL_URL="https://manualia.onrender.com")
    assert cfg.frontend_origin == "https://midominio.com"


def test_cookie_refresh_incluye_el_prefijo_de_la_api(config_con):
    assert ruta_cookie_refresh() == "/auth"
    config_con(API_PREFIJO="/api")
    assert ruta_cookie_refresh() == "/api/auth"


# --- IP del cliente (límites de intentos) ---

def _peticion(cabeceras: dict[str, str]) -> Request:
    return Request({
        "type": "http",
        "headers": [(k.lower().encode(), v.encode()) for k, v in cabeceras.items()],
        "client": ("10.0.0.1", 1234),
    })


def test_sin_proxy_se_usa_la_ip_de_la_conexion_e_ignora_cabeceras():
    assert ip_cliente(_peticion({"X-Forwarded-For": "1.1.1.1"})) == "10.0.0.1"


def test_detras_del_proxy_se_usa_la_ultima_ip_reenviada(config_con):
    config_con(IP_DESDE_PROXY="true")
    # La primera la puede inventar el cliente; la última la agregó el proxy.
    assert ip_cliente(_peticion({"X-Forwarded-For": "6.6.6.6, 203.0.113.7"})) == "203.0.113.7"
    assert ip_cliente(_peticion({})) == "10.0.0.1"


# --- Servicio único: SPA + API ---

@pytest.fixture
def cliente_produccion(tmp_path: Path):
    from app.produccion import crear_app

    estaticos = tmp_path / "static"
    estaticos.mkdir()
    (estaticos / "index.html").write_text("<app-root></app-root>", encoding="utf-8")
    (estaticos / "main-ABCD1234.js").write_text("console.log(1)", encoding="utf-8")
    (estaticos / "favicon.ico").write_bytes(b"\x00")
    (tmp_path / "secreto.txt").write_text("NO-DEBE-VERSE", encoding="utf-8")
    return TestClient(crear_app(estaticos))


def test_la_api_vive_bajo_api(cliente_produccion):
    respuesta = cliente_produccion.get("/api/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


def test_rutas_de_angular_devuelven_index(cliente_produccion):
    for ruta in ("/", "/manuales/123", "/preguntar"):
        respuesta = cliente_produccion.get(ruta)
        assert respuesta.status_code == 200
        assert "app-root" in respuesta.text
        assert respuesta.headers["cache-control"] == "no-cache"


def test_head_en_la_raiz_responde_200(cliente_produccion):
    assert cliente_produccion.head("/").status_code == 200


def test_archivos_con_hash_se_cachean_y_los_demas_no(cliente_produccion):
    assert "immutable" in cliente_produccion.get("/main-ABCD1234.js").headers["cache-control"]
    assert cliente_produccion.get("/favicon.ico").headers["cache-control"] == "no-cache"


def test_no_se_puede_salir_de_la_carpeta_del_frontend(cliente_produccion):
    for ruta in ("/..%2Fsecreto.txt", "/%2E%2E/secreto.txt"):
        assert "NO-DEBE-VERSE" not in cliente_produccion.get(ruta).text


def test_cabeceras_de_seguridad(cliente_produccion):
    cabeceras = cliente_produccion.get("/").headers
    assert cabeceras["x-content-type-options"] == "nosniff"
    assert cabeceras["x-frame-options"] == "DENY"
    assert "max-age" in cabeceras["strict-transport-security"]


def test_ruta_inexistente_de_la_api_no_devuelve_la_spa(cliente_produccion):
    assert cliente_produccion.get("/api/no-existe").status_code == 404


# --- Correo vía Apps Script ---

def test_correo_via_apps_script_envia_secreto_y_contenido():
    recibido: dict = {}

    def responder(peticion: httpx.Request) -> httpx.Response:
        recibido.update(json.loads(peticion.content))
        return httpx.Response(200, json={"ok": True})

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    EnviadorAppsScript("https://script.google.com/x/exec", "s3creto", cliente).enviar("a@b.com", "Asunto", "<p>Hola</p>")
    assert recibido == {
        "secreto": "s3creto", "accion": "correo", "para": "a@b.com", "asunto": "Asunto", "html": "<p>Hola</p>",
    }


def test_correo_via_apps_script_no_rompe_si_falla(caplog):
    respuesta = httpx.Response(200, json={"ok": False, "error": "cuota agotada"})
    cliente = httpx.Client(transport=httpx.MockTransport(lambda _: respuesta))
    EnviadorAppsScript("https://script.google.com/x/exec", "s", cliente).enviar("a@b.com", "A", "h")
    assert "cuota agotada" in caplog.text


def test_se_elige_apps_script_solo_si_esta_activado_y_configurado(config_con):
    assert isinstance(obtener_enviador(), EnviadorConsola)
    config_con(CORREO_VIA_APPS_SCRIPT="true")
    assert isinstance(obtener_enviador(), EnviadorConsola)  # falta la URL y el secreto
    config_con(APPS_SCRIPT_URL="https://script.google.com/x/exec", APPS_SCRIPT_SECRETO="s")
    assert isinstance(obtener_enviador(), EnviadorAppsScript)
