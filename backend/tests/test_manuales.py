from app.ia import obtener_generador_sop
from app.ia.falsos import GeneradorSOPQueFalla
from app.main import app

NOTAS = """Anular una venta
Revisar que la separación tenga menos de 7 días
Pedir la aprobación de Administración por correo
Registrar la anulación en el sistema de ventas"""


def crear_manual(cliente, notas=NOTAS, area="Ventas"):
    return cliente.post("/manuales/desde-texto", json={"notas": notas, "area": area})


def sop_editado(manual: dict, **cambios) -> dict:
    return {**manual["contenido"], **cambios}


# --- Generar desde texto ---

def test_editor_genera_borrador_desde_texto(logueado_como, generador):
    editor = logueado_como()
    respuesta = crear_manual(editor)
    assert respuesta.status_code == 201
    manual = respuesta.json()
    assert manual["estado"] == "borrador"
    assert manual["fuente"] == "texto"
    assert manual["titulo"] == "Anular una venta"
    assert manual["area"] == "Ventas"
    assert [p["numero"] for p in manual["contenido"]["pasos"]] == [1, 2, 3]
    assert generador.llamadas == [NOTAS]


def test_generar_sin_sesion(cliente):
    assert crear_manual(cliente).status_code == 401


def test_notas_demasiado_cortas(logueado_como):
    assert crear_manual(logueado_como(), notas="muy corto").status_code == 422


def test_si_la_ia_falla_responde_502_y_no_guarda(logueado_como):
    editor = logueado_como()
    app.dependency_overrides[obtener_generador_sop] = lambda: GeneradorSOPQueFalla()
    assert crear_manual(editor).status_code == 502
    assert editor.get("/manuales").json() == []


# --- Listar y ver ---

def test_listar_con_filtros(logueado_como):
    editor = logueado_como()
    crear_manual(editor, area="Ventas")
    crear_manual(editor, notas="Enviar el reporte semanal\nExportar las ventas\nEnviar por correo",
                 area="Administración")

    assert len(editor.get("/manuales").json()) == 2
    assert [m["area"] for m in editor.get("/manuales", params={"area": "Administración"}).json()] == [
        "Administración"]
    assert len(editor.get("/manuales", params={"q": "anular"}).json()) == 1
    assert len(editor.get("/manuales", params={"estado": "publicado"}).json()) == 0


def test_ver_manual_inexistente(logueado_como):
    respuesta = logueado_como().get("/manuales/00000000-0000-0000-0000-000000000000")
    assert respuesta.status_code == 404


# --- Editar y borrar (permisos) ---

def test_editor_edita_su_borrador(logueado_como):
    editor = logueado_como()
    manual = crear_manual(editor).json()
    respuesta = editor.put(f"/manuales/{manual['id']}",
                           json=sop_editado(manual, titulo="Anular una venta (v2)"))
    assert respuesta.status_code == 200
    assert respuesta.json()["titulo"] == "Anular una venta (v2)"


def test_editor_no_edita_manual_ajeno_pero_admin_si(logueado_como):
    autora = logueado_como("autora@ejemplo.com")
    otro = logueado_como("otro@ejemplo.com")
    admin = logueado_como("admin@ejemplo.com", rol="admin")
    manual = crear_manual(autora).json()
    cambio = sop_editado(manual, titulo="Cambiado")

    assert otro.put(f"/manuales/{manual['id']}", json=cambio).status_code == 403
    assert admin.put(f"/manuales/{manual['id']}", json=cambio).status_code == 200


def test_editar_con_sop_invalido(logueado_como):
    editor = logueado_como()
    manual = crear_manual(editor).json()
    assert editor.put(f"/manuales/{manual['id']}", json=sop_editado(manual, pasos=[])).status_code == 422


def test_reordenar_pasos_renumera(logueado_como):
    editor = logueado_como()
    manual = crear_manual(editor).json()
    pasos = list(reversed(manual["contenido"]["pasos"]))
    respuesta = editor.put(f"/manuales/{manual['id']}", json=sop_editado(manual, pasos=pasos))
    nuevos = respuesta.json()["contenido"]["pasos"]
    assert [p["numero"] for p in nuevos] == [1, 2, 3]
    assert nuevos[0]["accion"] == pasos[0]["accion"]


def test_borrar_propio_borrador(logueado_como):
    editor = logueado_como()
    manual = crear_manual(editor).json()
    assert editor.delete(f"/manuales/{manual['id']}").status_code == 204
    assert editor.get(f"/manuales/{manual['id']}").status_code == 404


def test_editor_no_borra_manual_ajeno(logueado_como):
    autora = logueado_como("autora@ejemplo.com")
    otro = logueado_como("otro@ejemplo.com")
    manual = crear_manual(autora).json()
    assert otro.delete(f"/manuales/{manual['id']}").status_code == 403
