"""Endpoints de autenticación: registro, verificación, login, refresh, logout y recuperación."""
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import obtener_config
from app.correo import (
    EnviadorCorreo,
    correo_contrasena_cambiada,
    correo_recuperacion,
    correo_verificacion,
    obtener_enviador,
)
from app.db import obtener_sesion
from app.dependencias import obtener_usuario_actual
from app.esquemas import LoginIn, Mensaje, OlvideIn, RegistroIn, RestablecerIn, UsuarioOut
from app.limites import bloqueo, limiter
from app.modelos import Token, Usuario
from app.seguridad import (
    COOKIE_REFRESH,
    HASH_FICTICIO,
    VerificadorTurnstile,
    ahora,
    borrar_cookies,
    crear_access_token,
    crear_token,
    hashear_contrasena,
    hashear_token,
    obtener_verificador_turnstile,
    poner_cookies,
    verificar_contrasena,
    vence_en,
)

router = APIRouter(prefix="/auth", tags=["auth"])

CREDENCIALES_INVALIDAS = "Credenciales inválidas"
SESION_INVALIDA = "Sesión inválida o vencida"
ENLACE_INVALIDO = "El enlace es inválido, ya fue usado o venció"
MENSAJE_OLVIDE = "Si el correo existe, te enviamos un enlace para restablecer tu contraseña"


# --- Ayudantes ---

def _ip(request: Request) -> str:
    return request.client.host if request.client else "desconocida"


def _exigir_turnstile(verificar: VerificadorTurnstile, token: str, request: Request) -> None:
    if not verificar(token, _ip(request)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No pudimos verificar que no eres un bot")


def _emitir_token(sesion: Session, usuario_id: uuid.UUID, tipo: str, *, minutos: int = 0, dias: int = 0) -> str:
    token, hash_token = crear_token()
    sesion.add(Token(usuario_id=usuario_id, tipo=tipo, hash_token=hash_token,
                     vence_en=vence_en(minutos=minutos, dias=dias)))
    return token


def _consumir_token(sesion: Session, token: str, tipo: str) -> Token | None:
    """Marca el token como usado si es válido. `with_for_update` evita que dos
    peticiones simultáneas usen el mismo token."""
    fila = sesion.scalar(
        select(Token)
        .where(Token.hash_token == hashear_token(token), Token.tipo == tipo)
        .with_for_update()
    )
    if fila is None or fila.usado_en is not None or fila.vence_en <= ahora():
        return None
    fila.usado_en = ahora()
    return fila


def _revocar_refresh(sesion: Session, usuario_id: uuid.UUID) -> None:
    sesion.execute(
        update(Token)
        .where(Token.usuario_id == usuario_id, Token.tipo == "refresh", Token.usado_en.is_(None))
        .values(usado_en=ahora())
    )


def _iniciar_sesion(sesion: Session, usuario: Usuario, response: Response) -> None:
    refresh = _emitir_token(sesion, usuario.id, "refresh", dias=obtener_config().refresh_dias)
    poner_cookies(response, crear_access_token(usuario.id, usuario.rol), refresh)


# --- Endpoints ---

@router.post("/registro", status_code=status.HTTP_201_CREATED, response_model=Mensaje)
@limiter.limit("5/minute")
def registro(
    datos: RegistroIn,
    request: Request,
    tareas: BackgroundTasks,
    sesion: Session = Depends(obtener_sesion),
    enviador: EnviadorCorreo = Depends(obtener_enviador),
    verificar: VerificadorTurnstile = Depends(obtener_verificador_turnstile),
):
    _exigir_turnstile(verificar, datos.turnstile_token, request)
    email = datos.email.lower()
    if sesion.scalar(select(Usuario.id).where(Usuario.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya está registrado")

    usuario = Usuario(nombre=datos.nombre.strip(), email=email, rol="editor", verificado=False,
                      hash_contrasena=hashear_contrasena(datos.contrasena))
    sesion.add(usuario)
    try:
        sesion.flush()  # obtiene el id generado por Postgres
    except IntegrityError:  # dos registros simultáneos con el mismo correo
        sesion.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya está registrado")
    token = _emitir_token(sesion, usuario.id, "verificacion", minutos=24 * 60)
    sesion.commit()

    enlace = f"{obtener_config().frontend_origin}/verificar?token={token}"
    tareas.add_task(enviador.enviar, email, *correo_verificacion(usuario.nombre, enlace))
    return {"mensaje": "Cuenta creada. Revisa tu correo para verificarla."}


@router.get("/verificar", response_model=Mensaje)
def verificar_correo(token: str, sesion: Session = Depends(obtener_sesion)):
    fila = _consumir_token(sesion, token, "verificacion")
    if fila is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, ENLACE_INVALIDO)
    sesion.get(Usuario, fila.usuario_id).verificado = True
    sesion.commit()
    return {"mensaje": "Correo verificado. Ya puedes iniciar sesión."}


@router.post("/login", response_model=UsuarioOut)
@limiter.limit("5/minute")
def login(
    datos: LoginIn,
    request: Request,
    response: Response,
    sesion: Session = Depends(obtener_sesion),
    verificar: VerificadorTurnstile = Depends(obtener_verificador_turnstile),
):
    ip = _ip(request)
    if bloqueo.esta_bloqueado(ip):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            "Demasiados intentos fallidos. Intenta de nuevo en 15 minutos.")
    _exigir_turnstile(verificar, datos.turnstile_token, request)

    usuario = sesion.scalar(select(Usuario).where(Usuario.email == datos.email.lower()))
    hash_a_comparar = usuario.hash_contrasena if usuario else HASH_FICTICIO
    contrasena_ok = verificar_contrasena(datos.contrasena, hash_a_comparar)
    if usuario is None or not contrasena_ok:
        bloqueo.registrar_fallo(ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, CREDENCIALES_INVALIDAS)

    bloqueo.limpiar(ip)
    if not usuario.verificado:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Verifica tu correo antes de iniciar sesión")

    _iniciar_sesion(sesion, usuario, response)
    sesion.commit()
    return usuario


@router.post("/refresh", response_model=UsuarioOut)
def refresh(request: Request, response: Response, sesion: Session = Depends(obtener_sesion)):
    token = request.cookies.get(COOKIE_REFRESH)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)

    fila = sesion.scalar(
        select(Token)
        .where(Token.hash_token == hashear_token(token), Token.tipo == "refresh")
        .with_for_update()
    )
    if fila is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)
    if fila.usado_en is not None:
        # Alguien reutilizó un refresh ya rotado: posible robo. Cerramos TODAS sus sesiones.
        _revocar_refresh(sesion, fila.usuario_id)
        sesion.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)
    if fila.vence_en <= ahora():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, SESION_INVALIDA)

    fila.usado_en = ahora()  # rotación: cada refresh sirve una sola vez
    usuario = sesion.get(Usuario, fila.usuario_id)
    _iniciar_sesion(sesion, usuario, response)
    sesion.commit()
    return usuario


@router.post("/logout", response_model=Mensaje)
def logout(request: Request, response: Response, sesion: Session = Depends(obtener_sesion)):
    token = request.cookies.get(COOKIE_REFRESH)
    if token:
        sesion.execute(
            update(Token)
            .where(Token.hash_token == hashear_token(token), Token.tipo == "refresh",
                   Token.usado_en.is_(None))
            .values(usado_en=ahora())
        )
        sesion.commit()
    borrar_cookies(response)
    return {"mensaje": "Sesión cerrada"}


@router.post("/olvide", response_model=Mensaje)
@limiter.limit("3/minute")
def olvide(
    datos: OlvideIn,
    request: Request,
    tareas: BackgroundTasks,
    sesion: Session = Depends(obtener_sesion),
    enviador: EnviadorCorreo = Depends(obtener_enviador),
):
    usuario = sesion.scalar(select(Usuario).where(Usuario.email == datos.email.lower()))
    if usuario is not None:
        token = _emitir_token(sesion, usuario.id, "recuperacion", minutos=30)
        sesion.commit()
        enlace = f"{obtener_config().frontend_origin}/restablecer?token={token}"
        tareas.add_task(enviador.enviar, usuario.email, *correo_recuperacion(usuario.nombre, enlace))
    # Misma respuesta exista o no la cuenta: no revelamos qué correos están registrados.
    return {"mensaje": MENSAJE_OLVIDE}


@router.post("/restablecer", response_model=Mensaje)
@limiter.limit("5/minute")
def restablecer(
    datos: RestablecerIn,
    request: Request,
    tareas: BackgroundTasks,
    sesion: Session = Depends(obtener_sesion),
    enviador: EnviadorCorreo = Depends(obtener_enviador),
):
    fila = _consumir_token(sesion, datos.token, "recuperacion")
    if fila is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, ENLACE_INVALIDO)

    usuario = sesion.get(Usuario, fila.usuario_id)
    usuario.hash_contrasena = hashear_contrasena(datos.contrasena)
    usuario.verificado = True  # usar el enlace del correo ya demuestra que el correo es suyo
    _revocar_refresh(sesion, usuario.id)  # cierra todas las sesiones abiertas
    sesion.commit()

    tareas.add_task(enviador.enviar, usuario.email, *correo_contrasena_cambiada(usuario.nombre))
    return {"mensaje": "Contraseña actualizada. Inicia sesión con tu nueva contraseña."}


@router.get("/yo", response_model=UsuarioOut)
def yo(usuario: Usuario = Depends(obtener_usuario_actual)):
    return usuario
