"""Base de conocimiento (RAG simple): fragmentar SOPs, indexarlos y buscarlos con pgvector."""
import uuid
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.esquemas import SOP
from app.ia import Embeddings
from app.modelos import Fragmento, Manual


def fragmentar(sop: SOP) -> list[str]:
    """Un fragmento de resumen + uno por paso. Cada fragmento repite el título del manual
    para que tenga sentido por sí solo cuando se recupera suelto."""
    resumen = [f"Manual: {sop.titulo}.", f"Área: {sop.area}.", f"Objetivo: {sop.objetivo}.", f"Alcance: {sop.alcance}."]
    if sop.responsables:
        resumen.append("Responsables: " + ", ".join(sop.responsables) + ".")
    if sop.requisitos_previos:
        resumen.append("Antes de empezar: " + "; ".join(sop.requisitos_previos) + ".")
    if sop.advertencias:
        resumen.append("Advertencias: " + "; ".join(sop.advertencias) + ".")
    for faq in sop.preguntas_frecuentes:
        resumen.append(f"Pregunta frecuente: {faq.pregunta} Respuesta: {faq.respuesta}")

    total = len(sop.pasos)
    pasos = [
        f"Manual: {sop.titulo}. Paso {p.numero} de {total}: {p.accion}. {p.detalle} Responsable: {p.responsable}."
        for p in sop.pasos
    ]
    return [" ".join(resumen), *pasos]


def indexar(sesion: Session, manual: Manual, embeddings: Embeddings) -> int:
    """Reemplaza los fragmentos del manual por los de su versión actual. No hace commit:
    quien llama decide (así, si después falla Apps Script, no queda nada a medias)."""
    textos = fragmentar(SOP.model_validate(manual.contenido))
    vectores = embeddings.embeber_documentos(textos)  # primero la IA: si falla, no se borra nada
    sesion.execute(delete(Fragmento).where(Fragmento.manual_id == manual.id))
    sesion.add_all(Fragmento(manual_id=manual.id, texto=t, embedding=v) for t, v in zip(textos, vectores))
    return len(textos)


@dataclass(frozen=True)
class Resultado:
    manual_id: uuid.UUID
    titulo: str
    texto: str
    distancia: float


def buscar(sesion: Session, vector: list[float], limite: int, distancia_maxima: float) -> list[Resultado]:
    """Los `limite` fragmentos más cercanos (distancia coseno, operador <=> de pgvector)
    de manuales PUBLICADOS, descartando los que están demasiado lejos para ser relevantes."""
    distancia = Fragmento.embedding.cosine_distance(vector).label("distancia")
    filas = sesion.execute(
        select(Fragmento.texto, Manual.id, Manual.titulo, distancia)
        .join(Manual, Manual.id == Fragmento.manual_id)
        .where(Manual.estado == "publicado")
        .order_by(distancia)
        .limit(limite)
    ).all()
    return [
        Resultado(manual_id=f.id, titulo=f.titulo, texto=f.texto, distancia=float(f.distancia))
        for f in filas
        if f.distancia <= distancia_maxima
    ]
