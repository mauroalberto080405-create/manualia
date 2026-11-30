"""POST /preguntar: la base de conocimiento responde SOLO con los manuales publicados y los cita."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import obtener_config
from app.conocimiento import buscar
from app.db import obtener_sesion
from app.dependencias import obtener_usuario_actual
from app.esquemas import Cita, PreguntaIn, RespuestaOut
from app.ia import Embeddings, ErrorIA, FragmentoContexto, Respondedor, obtener_embeddings, obtener_respondedor
from app.ia.prompts import SIN_RESULTADOS
from app.limites import limiter
from app.modelos import Usuario

router = APIRouter(tags=["conocimiento"])

NO_ENCONTRADO = RespuestaOut(respuesta=SIN_RESULTADOS, encontrado=False, citas=[])
ERROR_IA = "La IA no pudo responder ahora. Intenta de nuevo en unos segundos."


@router.post("/preguntar", response_model=RespuestaOut)
@limiter.limit("20/minute")
def preguntar(
    datos: PreguntaIn,
    request: Request,
    _: Usuario = Depends(obtener_usuario_actual),
    sesion: Session = Depends(obtener_sesion),
    embeddings: Embeddings = Depends(obtener_embeddings),
    respondedor: Respondedor = Depends(obtener_respondedor),
):
    cfg = obtener_config()

    # 1. Recuperar: embedding de la pregunta → fragmentos más cercanos en pgvector.
    try:
        vector = embeddings.embeber_consulta(datos.pregunta)
    except ErrorIA:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, ERROR_IA)
    resultados = buscar(sesion, vector, cfg.rag_max_fragmentos, cfg.rag_distancia_maxima)
    if not resultados:
        return NO_ENCONTRADO  # ni siquiera se llama al modelo: no hay nada en qué basarse

    # 2. Generar: la IA responde solo con esos fragmentos.
    fragmentos = [FragmentoContexto(manual_id=str(r.manual_id), titulo=r.titulo, texto=r.texto) for r in resultados]
    try:
        ia = respondedor.responder(datos.pregunta, fragmentos)
    except ErrorIA:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, ERROR_IA)
    if not ia.encontrado:
        return NO_ENCONTRADO

    # 3. Citas: solo se aceptan manuales que de verdad estaban en el contexto (la IA no puede inventarlos).
    titulos = {str(r.manual_id): r.titulo for r in resultados}
    citados = [i for i in dict.fromkeys(ia.manuales_citados) if i in titulos]
    if not citados:  # respondió sin citar bien: se citan los manuales que recibió como contexto
        citados = list(titulos)
    return RespuestaOut(
        respuesta=ia.respuesta,
        encontrado=True,
        citas=[Cita(id=i, titulo=titulos[i]) for i in citados],
    )
