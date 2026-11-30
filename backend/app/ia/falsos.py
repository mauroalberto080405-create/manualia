"""Implementaciones falsas y deterministas para los tests (sin red ni costo)."""
from app.esquemas import POR_CONFIRMAR, SOP, Paso
from app.ia import ErrorIA


class GeneradorSOPFalso:
    """Primera línea de las notas = título; cada línea siguiente = un paso."""

    def __init__(self) -> None:
        self.llamadas: list[str] = []

    def generar(self, notas: str, area: str | None = None) -> SOP:
        self.llamadas.append(notas)
        lineas = [linea.strip() for linea in notas.strip().splitlines() if linea.strip()]
        titulo = lineas[0][:150] if len(lineas[0]) >= 3 else "Procedimiento"
        acciones = lineas[1:] or [notas.strip()[:200]]
        return SOP(
            titulo=titulo,
            area=area or POR_CONFIRMAR,
            objetivo=POR_CONFIRMAR,
            alcance=POR_CONFIRMAR,
            responsables=[],
            requisitos_previos=[],
            pasos=[Paso(numero=i, accion=a, detalle=POR_CONFIRMAR, responsable=POR_CONFIRMAR)
                   for i, a in enumerate(acciones, start=1)],
            advertencias=[],
            tiempo_estimado_min=None,
            preguntas_frecuentes=[],
        )


class GeneradorSOPQueFalla:
    def generar(self, notas: str, area: str | None = None) -> SOP:
        raise ErrorIA("falla simulada")
