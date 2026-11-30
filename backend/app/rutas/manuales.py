"""CRUD de manuales, generación del SOP con IA y publicación en Google Docs."""
import logging
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.audio import MAX_BYTES, validar_audio
from app.db import obtener_sesion
from app.dependencias import obtener_usuario_actual, requiere_rol
from app.esquemas import SOP, ManualDesdeTextoIn, ManualOut, ManualResumen
from app.conocimiento import indexar
from app.ia import (
    Embeddings,
    ErrorIA,
    GeneradorSOP,
    TranscriptorIA,
    obtener_embeddings,
    obtener_generador_sop,
    obtener_transcriptor,
)
from app.integraciones.apps_script import (
    ErrorPublicacion,
    PublicadorDocs,
    extraer_doc_id,
    obtener_publicador,
)
from app.limites import limiter
from app.modelos import Manual, Usuario

log = logging.getLogger("manualia.manuales")
router = APIRouter(prefix="/manuales", tags=["manuales"])

editor_o_admin = requiere_rol("editor", "admin")
solo_admin = requiere_rol("admin")


def _obtener_o_404(sesion: Session, manual_id: uuid.UUID) -> Manual:
    manual = sesion.get(Manual, manual_id)
    if manual is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Manual no encontrado")
    return manual


def _exigir_permiso(manual: Manual, usuario: Usuario) -> None:
    """Un editor solo toca SUS borradores; el admin puede todo."""
    if usuario.rol == "admin":
        return
    if manual.autor_id != usuario.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo puedes modificar tus propios manuales")
    if manual.estado == "publicado":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo un admin puede modificar un manual publicado")


def _aplicar_sop(manual: Manual, sop: SOP) -> None:
    # Las columnas sueltas duplican campos del JSON para poder filtrar y buscar rápido.
    manual.titulo = sop.titulo
    manual.area = sop.area
    manual.objetivo = sop.objetivo
    manual.contenido = sop.model_dump(mode="json")


@router.post("/desde-texto", status_code=status.HTTP_201_CREATED, response_model=ManualOut)
@limiter.limit("10/minute")
def crear_desde_texto(
    datos: ManualDesdeTextoIn,
    request: Request,
    usuario: Usuario = Depends(editor_o_admin),
    sesion: Session = Depends(obtener_sesion),
    generador: GeneradorSOP = Depends(obtener_generador_sop),
):
    try:
        sop = generador.generar(datos.notas, datos.area)
    except ErrorIA:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "La IA no pudo generar el manual. Intenta de nuevo en unos segundos.")

    manual = Manual(fuente="texto", transcripcion=datos.notas, estado="borrador", autor_id=usuario.id)
    _aplicar_sop(manual, sop)
    sesion.add(manual)
    sesion.commit()
    sesion.refresh(manual)
    return manual


MINIMO_TRANSCRIPCION = 30  # igual que el mínimo de notas en desde-texto


@router.post("/desde-audio", status_code=status.HTTP_201_CREATED, response_model=ManualOut)
@limiter.limit("5/minute")
def crear_desde_audio(
    request: Request,
    archivo: UploadFile = File(..., description="Audio MP3, M4A o WAV de hasta 10 MB y 5 minutos"),
    area: str | None = Form(default=None, max_length=60),
    usuario: Usuario = Depends(editor_o_admin),
    sesion: Session = Depends(obtener_sesion),
    transcriptor: TranscriptorIA = Depends(obtener_transcriptor),
    generador: GeneradorSOP = Depends(obtener_generador_sop),
):
    """Audio → transcripción (Gemini) → SOP en borrador. El audio no se guarda: solo su transcripción."""
    # Se lee como máximo 1 byte más del límite: suficiente para saber si se pasó, sin cargar todo.
    datos = archivo.file.read(MAX_BYTES + 1)
    audio = validar_audio(datos)

    try:
        transcripcion = transcriptor.transcribir(datos, audio.mime)
    except ErrorIA:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "La IA no pudo transcribir el audio. Intenta de nuevo en unos segundos.")
    if len(transcripcion.strip()) < MINIMO_TRANSCRIPCION:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "No se entendió suficiente en el audio. Graba más cerca del micrófono o explica más el proceso.")

    try:
        sop = generador.generar(transcripcion, area or None)
    except ErrorIA:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "La IA no pudo generar el manual. Intenta de nuevo en unos segundos.")

    manual = Manual(fuente="audio", transcripcion=transcripcion, estado="borrador", autor_id=usuario.id)
    _aplicar_sop(manual, sop)
    sesion.add(manual)
    sesion.commit()
    sesion.refresh(manual)
    log.info("Manual %s creado desde audio %s de %.0f s", manual.id, audio.formato, audio.segundos)
    return manual


@router.get("", response_model=list[ManualResumen])
def listar(
    area: str | None = None,
    estado: str | None = None,
    q: str | None = None,
    _: Usuario = Depends(obtener_usuario_actual),
    sesion: Session = Depends(obtener_sesion),
):
    consulta = select(Manual).order_by(Manual.actualizado_en.desc())
    if area:
        consulta = consulta.where(Manual.area == area)
    if estado:
        consulta = consulta.where(Manual.estado == estado)
    if q:
        patron = f"%{q}%"  # SQLAlchemy lo envía como parámetro: sin inyección SQL
        consulta = consulta.where(or_(Manual.titulo.ilike(patron), Manual.objetivo.ilike(patron)))
    return sesion.scalars(consulta).all()


@router.get("/{manual_id}", response_model=ManualOut)
def ver(
    manual_id: uuid.UUID,
    _: Usuario = Depends(obtener_usuario_actual),
    sesion: Session = Depends(obtener_sesion),
):
    return _obtener_o_404(sesion, manual_id)


@router.put("/{manual_id}", response_model=ManualOut)
def editar(
    manual_id: uuid.UUID,
    sop: SOP,
    usuario: Usuario = Depends(editor_o_admin),
    sesion: Session = Depends(obtener_sesion),
):
    manual = _obtener_o_404(sesion, manual_id)
    _exigir_permiso(manual, usuario)
    _aplicar_sop(manual, sop)
    sesion.commit()
    sesion.refresh(manual)
    return manual


@router.post("/{manual_id}/publicar", response_model=ManualOut)
@limiter.limit("10/minute")
def publicar(
    manual_id: uuid.UUID,
    request: Request,
    # El rol va ANTES que el publicador: un editor recibe 403 aunque Apps Script no esté configurado.
    _: Usuario = Depends(solo_admin),
    sesion: Session = Depends(obtener_sesion),
    publicador: PublicadorDocs = Depends(obtener_publicador),
    embeddings: Embeddings = Depends(obtener_embeddings),
):
    """Supervisión humana: solo un admin publica. Indexa el manual en la base de conocimiento,
    crea (o actualiza) el Google Doc y avisa al equipo. Todo o nada: un solo commit al final."""
    manual = _obtener_o_404(sesion, manual_id)
    sop = SOP.model_validate(manual.contenido)
    try:
        indexar(sesion, manual, embeddings)
    except ErrorIA:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                            "No se pudo indexar el manual en la base de conocimiento. Intenta de nuevo.")
    try:
        # Si ya tenía un Doc, se reescribe ese mismo (no se crean duplicados en Drive).
        doc = publicador.publicar(sop, extraer_doc_id(manual.url_google_doc))
    except ErrorPublicacion as error:
        log.warning("No se pudo publicar el manual %s: %s", manual_id, error)
        sesion.rollback()  # deshace la indexación: el manual sigue en borrador y sin fragmentos nuevos
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"No se pudo publicar en Google Docs: {error}")

    manual.estado = "publicado"
    manual.url_google_doc = doc.url
    sesion.commit()
    sesion.refresh(manual)
    return manual


@router.delete("/{manual_id}", status_code=status.HTTP_204_NO_CONTENT)
def borrar(
    manual_id: uuid.UUID,
    usuario: Usuario = Depends(editor_o_admin),
    sesion: Session = Depends(obtener_sesion),
):
    manual = _obtener_o_404(sesion, manual_id)
    _exigir_permiso(manual, usuario)
    sesion.delete(manual)
    sesion.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
