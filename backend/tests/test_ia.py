from types import SimpleNamespace

import httpx
import pytest
from google.genai import errors

from app.esquemas import SOP
from app.ia import ErrorIA
from app.ia.gemini import GeneradorSOPGemini
from app.ia.prompts import INSTRUCCIONES_SOP, construir_prompt_sop

SOP_JSON = SOP.model_validate({
    "titulo": "Agendar visita", "area": "Ventas", "objetivo": "x", "alcance": "x",
    "responsables": [], "requisitos_previos": [], "advertencias": [], "preguntas_frecuentes": [],
    "tiempo_estimado_min": None, "pasos": [{"numero": 1, "accion": "a", "detalle": "", "responsable": ""}],
}).model_dump_json()


class ModelosFalsos:
    """Imita `cliente.models`: devuelve (o lanza) lo que le digamos, en orden."""

    def __init__(self, *resultados):
        self.resultados = list(resultados)
        self.llamadas = 0
        self.modelos_usados: list[str] = []

    def generate_content(self, *, model, **_):
        self.llamadas += 1
        self.modelos_usados.append(model)
        resultado = self.resultados.pop(0)
        if isinstance(resultado, Exception):
            raise resultado
        return SimpleNamespace(text=resultado)


def gemini_con(*resultados, modelos=("modelo-a",)) -> tuple[GeneradorSOPGemini, ModelosFalsos]:
    generador = GeneradorSOPGemini(api_key="clave-falsa", modelos=modelos, esperas=(0, 0))
    modelos = ModelosFalsos(*resultados)
    generador._cliente = SimpleNamespace(models=modelos)
    return generador, modelos


def error_api(codigo: int) -> errors.APIError:
    clase = errors.ServerError if codigo >= 500 else errors.ClientError
    return clase(codigo, {"error": {"code": codigo, "message": "simulado", "status": "X"}})


def test_gemini_reintenta_si_hay_alta_demanda():
    generador, modelos = gemini_con(error_api(503), error_api(429), SOP_JSON)
    assert generador.generar("notas de prueba").titulo == "Agendar visita"
    assert modelos.llamadas == 3


def test_gemini_se_rinde_tras_3_intentos():
    generador, modelos = gemini_con(error_api(503), error_api(503), error_api(503))
    with pytest.raises(ErrorIA):
        generador.generar("notas de prueba")
    assert modelos.llamadas == 3


def test_gemini_no_reintenta_errores_permanentes():
    generador, modelos = gemini_con(error_api(404), SOP_JSON)  # p. ej. modelo inexistente
    with pytest.raises(ErrorIA):
        generador.generar("notas de prueba")
    assert modelos.llamadas == 1


def test_gemini_pasa_al_modelo_de_respaldo_si_el_principal_esta_saturado():
    generador, modelos = gemini_con(error_api(503), error_api(503), error_api(503), SOP_JSON,
                                    modelos=("principal", "respaldo"))
    assert generador.generar("notas de prueba").titulo == "Agendar visita"
    assert modelos.modelos_usados == ["principal"] * 3 + ["respaldo"]


def test_gemini_timeout_salta_al_siguiente_modelo_sin_reintentar():
    generador, modelos = gemini_con(httpx.ReadTimeout("lento"), SOP_JSON, modelos=("lento", "rapido"))
    assert generador.generar("notas de prueba").titulo == "Agendar visita"
    assert modelos.modelos_usados == ["lento", "rapido"]


class ReadTimeout(Exception):
    """Imita httpx2.ReadTimeout: se llama igual que la de httpx pero NO hereda de ella."""


def test_timeout_de_otra_libreria_tambien_salta_al_siguiente_modelo():
    generador, modelos = gemini_con(ReadTimeout("lento"), SOP_JSON, modelos=("lento", "rapido"))
    assert generador.generar("notas de prueba").titulo == "Agendar visita"
    assert modelos.modelos_usados == ["lento", "rapido"]


def test_timeout_envuelto_en_otra_excepcion_se_detecta():
    from app.ia.gemini import es_timeout

    try:
        try:
            raise ReadTimeout("lento")
        except ReadTimeout as interno:
            raise RuntimeError("error del SDK") from interno
    except RuntimeError as externo:
        assert es_timeout(externo)
    assert not es_timeout(ValueError("otra cosa"))


def test_gemini_504_salta_al_siguiente_modelo_sin_reintentar():
    generador, modelos = gemini_con(error_api(504), SOP_JSON, modelos=("lento", "rapido"))
    assert generador.generar("notas de prueba").titulo == "Agendar visita"
    assert modelos.modelos_usados == ["lento", "rapido"]


def test_gemini_json_invalido_es_error_ia():
    generador, _ = gemini_con('{"titulo": "x"}')
    with pytest.raises(ErrorIA):
        generador.generar("notas de prueba")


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
