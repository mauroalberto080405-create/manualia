from sqlalchemy import func, select

from app.conocimiento import fragmentar
from app.esquemas import SOP
from app.ia import RespuestaIA, obtener_embeddings, obtener_respondedor
from app.ia.falsos import EmbeddingsFalso
from app.ia.prompts import SIN_RESULTADOS
from app.integraciones.apps_script import PublicadorFalso, obtener_publicador
from app.main import app
from app.modelos import Fragmento

ANULAR = """Anular una venta
Revisar que la separación tenga menos de 7 días antes de anular
Enviar el formato de anulación a Administración
Cambiar el estado de la venta a anulada en el sistema"""

VISITA = """Agendar una visita a un lote
Confirmar día y hora con el cliente por WhatsApp
Registrar la visita en el calendario compartido
Enviar un recordatorio con la ubicación del lote"""


def publicar_manual(admin, notas: str, area: str = "Ventas") -> dict:
    manual = admin.post("/manuales/desde-texto", json={"notas": notas, "area": area}).json()
    respuesta = admin.post(f"/manuales/{manual['id']}/publicar")
    assert respuesta.status_code == 200
    return respuesta.json()


def contar_fragmentos(sesion, manual_id=None) -> int:
    consulta = select(func.count()).select_from(Fragmento)
    if manual_id:
        consulta = consulta.where(Fragmento.manual_id == manual_id)
    sesion.expire_all()
    return sesion.scalar(consulta)


def preguntar(cliente, pregunta: str):
    return cliente.post("/preguntar", json={"pregunta": pregunta})


# --- Fragmentación ---

def test_fragmentar_un_resumen_mas_un_fragmento_por_paso():
    sop = SOP.model_validate({
        "titulo": "Anular una venta", "area": "Ventas", "objetivo": "Revertir", "alcance": "Asesores",
        "responsables": ["Asesor"], "requisitos_previos": [], "advertencias": ["No borrar al cliente"],
        "preguntas_frecuentes": [{"pregunta": "¿Y si pasaron 8 días?", "respuesta": "No se devuelve"}],
        "tiempo_estimado_min": 10,
        "pasos": [{"numero": 1, "accion": "Revisar", "detalle": "", "responsable": "Asesor"},
                  {"numero": 2, "accion": "Registrar", "detalle": "", "responsable": "Admin"}],
    })
    fragmentos = fragmentar(sop)
    assert len(fragmentos) == 3
    assert all("Anular una venta" in f for f in fragmentos)  # cada uno se entiende solo
    assert "No borrar al cliente" in fragmentos[0] and "8 días" in fragmentos[0]
    assert "Paso 2 de 2: Registrar" in fragmentos[2]


# --- Indexación al publicar ---

def test_publicar_indexa_los_fragmentos(logueado_como, sesion):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = publicar_manual(admin, ANULAR)
    assert contar_fragmentos(sesion, manual["id"]) == 1 + 3  # resumen + 3 pasos


def test_volver_a_publicar_reemplaza_los_fragmentos(logueado_como, sesion):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = publicar_manual(admin, ANULAR)
    admin.post(f"/manuales/{manual['id']}/publicar")
    assert contar_fragmentos(sesion, manual["id"]) == 4  # no se duplican


def test_borrar_el_manual_borra_sus_fragmentos(logueado_como, sesion):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = publicar_manual(admin, ANULAR)
    admin.delete(f"/manuales/{manual['id']}")
    assert contar_fragmentos(sesion) == 0


def test_si_apps_script_falla_no_quedan_fragmentos(logueado_como, sesion):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = admin.post("/manuales/desde-texto", json={"notas": ANULAR, "area": "Ventas"}).json()
    app.dependency_overrides[obtener_publicador] = lambda: PublicadorFalso(falla=True)
    assert admin.post(f"/manuales/{manual['id']}/publicar").status_code == 502
    assert contar_fragmentos(sesion) == 0  # todo o nada


def test_si_fallan_los_embeddings_no_se_publica(logueado_como, publicador):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = admin.post("/manuales/desde-texto", json={"notas": ANULAR, "area": "Ventas"}).json()
    app.dependency_overrides[obtener_embeddings] = lambda: EmbeddingsFalso(falla=True)
    assert admin.post(f"/manuales/{manual['id']}/publicar").status_code == 502
    assert publicador.llamadas == []  # ni se llamó a Apps Script
    assert admin.get(f"/manuales/{manual['id']}").json()["estado"] == "borrador"


# --- /preguntar ---

def test_responde_y_cita_el_manual_correcto(logueado_como, respondedor):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    publicar_manual(admin, ANULAR)
    publicar_manual(admin, VISITA)

    respuesta = preguntar(admin, "¿Cómo anulo una venta?")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["encontrado"] is True
    assert [c["titulo"] for c in datos["citas"]] == ["Anular una venta"]
    pregunta, fragmentos = respondedor.llamadas[0]
    assert pregunta == "¿Cómo anulo una venta?"
    assert 1 <= len(fragmentos) <= 5
    assert fragmentos[0].titulo == "Anular una venta"  # el más cercano primero


def test_pregunta_sin_relacion_no_llama_a_la_ia(logueado_como, respondedor):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    publicar_manual(admin, ANULAR)
    datos = preguntar(admin, "¿Cuál es la capital de Francia?").json()
    assert datos == {"respuesta": SIN_RESULTADOS, "encontrado": False, "citas": []}
    assert respondedor.llamadas == []


def test_los_borradores_no_entran_a_la_base_de_conocimiento(logueado_como):
    editor = logueado_como()
    editor.post("/manuales/desde-texto", json={"notas": ANULAR, "area": "Ventas"})  # queda en borrador
    assert preguntar(editor, "¿Cómo anulo una venta?").json()["encontrado"] is False


def test_las_citas_inventadas_por_la_ia_se_descartan(logueado_como):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = publicar_manual(admin, ANULAR)

    class RespondedorMentiroso:
        def responder(self, pregunta, fragmentos):
            return RespuestaIA(respuesta="...", encontrado=True,
                               manuales_citados=["00000000-0000-0000-0000-000000000000"])

    app.dependency_overrides[obtener_respondedor] = lambda: RespondedorMentiroso()
    citas = preguntar(admin, "¿Cómo anulo una venta?").json()["citas"]
    assert [c["id"] for c in citas] == [manual["id"]]  # solo manuales que estaban en el contexto


def test_si_la_ia_dice_que_no_encontro_se_respeta(logueado_como):
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    publicar_manual(admin, ANULAR)

    class RespondedorPrudente:
        def responder(self, pregunta, fragmentos):
            return RespuestaIA(respuesta="algo", encontrado=False, manuales_citados=[])

    app.dependency_overrides[obtener_respondedor] = lambda: RespondedorPrudente()
    assert preguntar(admin, "¿Cómo anulo una venta?").json()["respuesta"] == SIN_RESULTADOS


def test_preguntar_requiere_sesion(cliente):
    assert preguntar(cliente, "¿Cómo anulo una venta?").status_code == 401


def test_pregunta_demasiado_corta(logueado_como):
    assert preguntar(logueado_como(), "¿?").status_code == 422


def test_si_fallan_los_embeddings_responde_502(logueado_como):
    editor = logueado_como()
    app.dependency_overrides[obtener_embeddings] = lambda: EmbeddingsFalso(falla=True)
    assert preguntar(editor, "¿Cómo anulo una venta?").status_code == 502
