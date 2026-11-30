import json

import httpx
import pytest

from app.esquemas import SOP
from app.integraciones.apps_script import (
    ErrorPublicacion,
    PublicadorAppsScript,
    PublicadorFalso,
    extraer_doc_id,
    obtener_publicador,
)
from app.main import app

NOTAS = """Anular una venta
Revisar que la separación tenga menos de 7 días
Registrar la anulación en el sistema de ventas"""


def crear_borrador(cliente):
    respuesta = cliente.post("/manuales/desde-texto", json={"notas": NOTAS, "area": "Ventas"})
    assert respuesta.status_code == 201
    return respuesta.json()


# --- Endpoint POST /manuales/{id}/publicar ---

def test_admin_publica_y_se_guarda_la_url(logueado_como, publicador):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = crear_borrador(admin)

    respuesta = admin.post(f"/manuales/{manual['id']}/publicar")
    assert respuesta.status_code == 200
    publicado = respuesta.json()
    assert publicado["estado"] == "publicado"
    assert publicado["url_google_doc"] == "https://docs.google.com/document/d/doc-falso-1/edit"

    sop_enviado, doc_id = publicador.llamadas[0]
    assert sop_enviado.titulo == "Anular una venta"
    assert doc_id is None  # primera vez: se crea un Doc nuevo


def test_volver_a_publicar_actualiza_el_mismo_doc(logueado_como, publicador):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = crear_borrador(admin)
    admin.post(f"/manuales/{manual['id']}/publicar")

    respuesta = admin.post(f"/manuales/{manual['id']}/publicar")
    assert respuesta.status_code == 200
    assert publicador.llamadas[1][1] == "doc-falso-1"  # se reescribe el Doc existente
    assert respuesta.json()["url_google_doc"] == "https://docs.google.com/document/d/doc-falso-1/edit"


def test_editor_no_puede_publicar(logueado_como, publicador):
    editor = logueado_como()
    manual = crear_borrador(editor)
    assert editor.post(f"/manuales/{manual['id']}/publicar").status_code == 403
    assert publicador.llamadas == []


def test_si_apps_script_falla_queda_en_borrador(logueado_como):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = crear_borrador(admin)
    app.dependency_overrides[obtener_publicador] = lambda: PublicadorFalso(falla=True)

    respuesta = admin.post(f"/manuales/{manual['id']}/publicar")
    assert respuesta.status_code == 502
    assert "Google Docs" in respuesta.json()["detail"]
    assert admin.get(f"/manuales/{manual['id']}").json()["estado"] == "borrador"


def test_publicar_manual_inexistente(logueado_como):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    assert admin.post("/manuales/00000000-0000-0000-0000-000000000000/publicar").status_code == 404


def test_sin_configuracion_responde_503(logueado_como):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = crear_borrador(admin)
    del app.dependency_overrides[obtener_publicador]  # usa la dependencia real, sin URL ni secreto
    respuesta = admin.post(f"/manuales/{manual['id']}/publicar")
    assert respuesta.status_code == 503
    assert "APPS_SCRIPT_URL" in respuesta.json()["detail"]


# --- Cliente real de Apps Script (con un transporte HTTP falso, sin red) ---

SOP_MINIMO = SOP.model_validate({
    "titulo": "Agendar visita", "area": "Ventas", "objetivo": "x", "alcance": "x",
    "responsables": [], "requisitos_previos": [], "advertencias": [], "preguntas_frecuentes": [],
    "tiempo_estimado_min": None, "pasos": [{"numero": 1, "accion": "a", "detalle": "", "responsable": ""}],
})


def publicador_con(manejador) -> PublicadorAppsScript:
    cliente = httpx.Client(transport=httpx.MockTransport(manejador), follow_redirects=True)
    return PublicadorAppsScript("https://script.google.com/macros/s/ID/exec", "secreto-de-prueba", cliente)


def test_envia_secreto_sop_y_doc_id_y_sigue_la_redireccion_de_google():
    recibido = {}

    def manejador(peticion: httpx.Request) -> httpx.Response:
        if peticion.url.host == "script.google.com":  # Apps Script siempre redirige
            recibido.update(json.loads(peticion.content))
            return httpx.Response(302, headers={"Location": "https://script.googleusercontent.com/echo?x=1"})
        return httpx.Response(200, json={"ok": True, "url": "https://docs.google.com/document/d/ABC/edit", "id": "ABC"})

    doc = publicador_con(manejador).publicar(SOP_MINIMO, doc_id="ANTERIOR")
    assert doc.url == "https://docs.google.com/document/d/ABC/edit"
    assert doc.doc_id == "ABC"
    assert recibido["secreto"] == "secreto-de-prueba"
    assert recibido["doc_id"] == "ANTERIOR"
    assert recibido["sop"]["titulo"] == "Agendar visita"


@pytest.mark.parametrize(
    ("respuesta", "fragmento"),
    [
        (httpx.Response(200, json={"ok": False, "error": "No autorizado"}), "No autorizado"),
        (httpx.Response(200, text="<html>Inicia sesión en Google</html>"), "Cualquier persona"),
        (httpx.Response(500, text="error"), "500"),
        (httpx.Response(200, json={"ok": True, "url": "https://sitio-raro.com/x", "id": "1"}), "incompleta"),
    ],
)
def test_errores_de_apps_script_se_traducen(respuesta, fragmento):
    with pytest.raises(ErrorPublicacion, match=fragmento):
        publicador_con(lambda _peticion: respuesta).publicar(SOP_MINIMO)


def test_sin_conexion_es_error_de_publicacion():
    def sin_red(peticion):
        raise httpx.ConnectError("sin red", request=peticion)

    with pytest.raises(ErrorPublicacion, match="contactar"):
        publicador_con(sin_red).publicar(SOP_MINIMO)


def test_guarda_la_url_estandar_aunque_google_devuelva_open_id():
    # doc.getUrl() de Apps Script devuelve la forma /open?id=..., no /document/d/...
    respuesta = httpx.Response(200, json={"ok": True, "url": "https://docs.google.com/open?id=XYZ-1", "id": "XYZ-1"})
    doc = publicador_con(lambda _peticion: respuesta).publicar(SOP_MINIMO)
    assert doc.url == "https://docs.google.com/document/d/XYZ-1/edit"
    assert doc.doc_id == "XYZ-1"


def test_extraer_doc_id():
    assert extraer_doc_id("https://docs.google.com/document/d/1AbC-x_9/edit") == "1AbC-x_9"
    assert extraer_doc_id("https://docs.google.com/open?id=10f7PZ0R-z9B") == "10f7PZ0R-z9B"
    assert extraer_doc_id(None) is None
    assert extraer_doc_id("https://otra-cosa.com") is None
