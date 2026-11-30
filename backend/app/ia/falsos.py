"""Implementaciones falsas y deterministas para los tests (sin red ni costo)."""
import hashlib
import math
import re
import unicodedata

from app.esquemas import POR_CONFIRMAR, SOP, Paso
from app.ia import ErrorIA, FragmentoContexto, RespuestaIA
from app.modelos import DIMENSION_EMBEDDING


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


PALABRAS_VACIAS = {"como", "para", "por", "con", "una", "uno", "los", "las", "del", "que", "cuando",
                   "donde", "manual", "paso", "confirmar", "responsable", "area", "objetivo", "alcance"}


def _raices(texto: str) -> list[str]:
    """Minúsculas, sin tildes, palabras de 3+ letras y solo sus 4 primeras letras
    ("anulo", "anular", "anulación" → "anul"): una "raíz" muy simple."""
    sin_tildes = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    palabras = re.findall(r"[a-z0-9]+", sin_tildes)
    return [p[:4] for p in palabras if len(p) >= 3 and p not in PALABRAS_VACIAS]


class EmbeddingsFalso:
    """Embeddings de "bolsa de palabras": textos que comparten palabras quedan cerca.
    No entiende sinónimos (eso lo hace el modelo real), pero basta para probar la búsqueda."""

    def __init__(self, falla: bool = False) -> None:
        self.textos_embebidos = 0
        self.falla = falla

    def _vector(self, texto: str) -> list[float]:
        vector = [0.0] * DIMENSION_EMBEDDING
        for raiz in _raices(texto) or ["vacio"]:
            vector[int(hashlib.md5(raiz.encode()).hexdigest(), 16) % DIMENSION_EMBEDDING] += 1.0
        norma = math.sqrt(sum(x * x for x in vector))
        return [x / norma for x in vector]

    def embeber_documentos(self, textos: list[str]) -> list[list[float]]:
        if self.falla:
            raise ErrorIA("falla simulada de embeddings")
        self.textos_embebidos += len(textos)
        return [self._vector(t) for t in textos]

    def embeber_consulta(self, texto: str) -> list[float]:
        if self.falla:
            raise ErrorIA("falla simulada de embeddings")
        return self._vector(texto)


class TranscriptorFalso:
    """Devuelve siempre el mismo texto (o lo que le digamos) y guarda lo que recibió."""

    def __init__(self, texto: str | None = None, falla: bool = False) -> None:
        self.texto = texto if texto is not None else (
            "Agendar una visita a un lote\n"
            "Confirmar con el cliente el día y la hora por WhatsApp\n"
            "Registrar la visita en el calendario compartido"
        )
        self.falla = falla
        self.recibidos: list[tuple[int, str]] = []

    def transcribir(self, audio: bytes, mime: str) -> str:
        if self.falla:
            raise ErrorIA("falla simulada de transcripción")
        self.recibidos.append((len(audio), mime))
        return self.texto


class RespondedorFalso:
    """Responde con el fragmento más cercano y cita su manual."""

    def __init__(self) -> None:
        self.llamadas: list[tuple[str, list[FragmentoContexto]]] = []

    def responder(self, pregunta: str, fragmentos: list[FragmentoContexto]) -> RespuestaIA:
        self.llamadas.append((pregunta, fragmentos))
        return RespuestaIA(
            respuesta=f"Según el manual: {fragmentos[0].texto}",
            encontrado=True,
            manuales_citados=[fragmentos[0].manual_id],
        )
