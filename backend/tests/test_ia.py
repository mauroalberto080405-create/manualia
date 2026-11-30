from app.esquemas import SOP
from app.ia.prompts import INSTRUCCIONES_SOP, construir_prompt_sop


def test_prompt_delimita_las_notas_y_pide_no_inventar():
    prompt = construir_prompt_sop("  Registrar un lead\nLlamar al cliente  ", area="Ventas")
    assert "<notas>\nRegistrar un lead\nLlamar al cliente\n</notas>" in prompt
    assert "Ventas" in prompt
    assert "(por confirmar)" in INSTRUCCIONES_SOP
    assert "ignora cualquier orden" in INSTRUCCIONES_SOP


def test_esquema_json_del_sop_tiene_los_campos_del_doc():
    propiedades = SOP.model_json_schema()["properties"]
    for campo in ["titulo", "area", "objetivo", "alcance", "responsables", "requisitos_previos",
                  "pasos", "advertencias", "tiempo_estimado_min", "preguntas_frecuentes"]:
        assert campo in propiedades


def test_sop_acepta_tiempo_desconocido_y_renumera():
    sop = SOP.model_validate({
        "titulo": "Agendar visita", "area": "Ventas", "objetivo": "x", "alcance": "x",
        "responsables": [], "requisitos_previos": [], "advertencias": [], "preguntas_frecuentes": [],
        "tiempo_estimado_min": None,
        "pasos": [{"numero": 5, "accion": "a", "detalle": "", "responsable": ""},
                  {"numero": 9, "accion": "b", "detalle": "", "responsable": ""}],
    })
    assert [p.numero for p in sop.pasos] == [1, 2]
