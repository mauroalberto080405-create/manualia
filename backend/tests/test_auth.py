from datetime import timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import update

from app.dependencias import requiere_rol
from app.limites import limiter
from app.modelos import Token, Usuario
from app.seguridad import ahora

CONTRASENA = "Secreta123"
EMAIL = "ana@ejemplo.com"


# --- Ayudantes ---

def registrar(cliente, email=EMAIL, contrasena=CONTRASENA):
    return cliente.post("/auth/registro", json={
        "nombre": "Ana", "email": email, "contrasena": contrasena, "turnstile_token": "x"})


def login(cliente, email=EMAIL, contrasena=CONTRASENA):
    return cliente.post("/auth/login", json={"email": email, "contrasena": contrasena, "turnstile_token": "x"})


def crear_usuario_verificado(cliente, correos, email=EMAIL):
    assert registrar(cliente, email).status_code == 201
    assert cliente.get("/auth/verificar", params={"token": correos.ultimo_token()}).status_code == 200


def refresh_con(cliente, token_refresh):
    """Llama a /auth/refresh enviando solo ese refresh token (sin el resto de cookies)."""
    cliente.cookies.clear()
    return cliente.post("/auth/refresh", headers={"Cookie": f"refresh_token={token_refresh}"})


# --- Registro y verificación ---

def test_registro_verificacion_login(cliente, correos):
    assert registrar(cliente).status_code == 201
    assert len(correos.enviados) == 1
    assert "/verificar?token=" in correos.enviados[0]["html"]

    assert login(cliente).status_code == 403  # aún no verificó su correo

    assert cliente.get("/auth/verificar", params={"token": correos.ultimo_token()}).status_code == 200

    respuesta = login(cliente)
    assert respuesta.status_code == 200
    assert respuesta.json()["email"] == EMAIL
    cookies = [c.lower() for c in respuesta.headers.get_list("set-cookie")]
    assert len(cookies) == 2
    assert all("httponly" in c and "secure" in c and "samesite=strict" in c for c in cookies)

    yo = cliente.get("/auth/yo")
    assert yo.status_code == 200
    assert yo.json()["rol"] == "editor"


@pytest.mark.parametrize("debil", ["Corta1", "sinmayuscula1", "SinNumeros"])
def test_registro_rechaza_contrasena_debil(cliente, debil):
    assert registrar(cliente, contrasena=debil).status_code == 422


def test_registro_email_duplicado(cliente):
    registrar(cliente)
    assert registrar(cliente, email="ANA@ejemplo.com").status_code == 409


def test_turnstile_invalido(cliente, turnstile):
    turnstile["valido"] = False
    assert registrar(cliente).status_code == 400
    assert login(cliente).status_code == 400


def test_token_de_verificacion_reutilizado(cliente, correos):
    registrar(cliente)
    token = correos.ultimo_token()
    assert cliente.get("/auth/verificar", params={"token": token}).status_code == 200
    assert cliente.get("/auth/verificar", params={"token": token}).status_code == 400


def test_token_de_verificacion_vencido(cliente, correos, sesion):
    registrar(cliente)
    sesion.execute(update(Token).values(vence_en=ahora() - timedelta(minutes=1)))
    sesion.commit()
    assert cliente.get("/auth/verificar", params={"token": correos.ultimo_token()}).status_code == 400


# --- Login ---

def test_login_errores_genericos(cliente, correos):
    crear_usuario_verificado(cliente, correos)
    mala = login(cliente, contrasena="Incorrecta1")
    inexistente = login(cliente, email="nadie@ejemplo.com")
    assert mala.status_code == inexistente.status_code == 401
    assert mala.json() == inexistente.json() == {"detail": "Credenciales inválidas"}


def test_limite_de_5_intentos_por_minuto(cliente, correos):
    crear_usuario_verificado(cliente, correos)
    for _ in range(5):
        assert login(cliente, contrasena="Incorrecta1").status_code == 401
    assert login(cliente).status_code == 429


def test_bloqueo_tras_10_fallos(cliente, correos):
    limiter.enabled = False  # aislamos el bloqueo del límite por minuto
    crear_usuario_verificado(cliente, correos)
    for _ in range(10):
        assert login(cliente, contrasena="Incorrecta1").status_code == 401
    assert login(cliente).status_code == 429  # ni con la contraseña correcta


# --- Refresh y logout ---

def test_refresh_rota_y_detecta_reutilizacion(cliente, correos):
    crear_usuario_verificado(cliente, correos)
    login(cliente)
    viejo = cliente.cookies["refresh_token"]

    assert cliente.post("/auth/refresh").status_code == 200
    nuevo = cliente.cookies["refresh_token"]
    assert nuevo != viejo

    assert refresh_con(cliente, viejo).status_code == 401  # reutilizar el viejo = alarma
    assert refresh_con(cliente, nuevo).status_code == 401  # ...y se revocaron todas las sesiones


def test_logout_revoca_el_refresh(cliente, correos):
    crear_usuario_verificado(cliente, correos)
    login(cliente)
    token = cliente.cookies["refresh_token"]
    assert cliente.post("/auth/logout").status_code == 200
    assert "access_token" not in cliente.cookies
    assert refresh_con(cliente, token).status_code == 401


def test_yo_sin_sesion(cliente):
    assert cliente.get("/auth/yo").status_code == 401


# --- Recuperación de contraseña ---

def test_olvide_no_revela_si_el_correo_existe(cliente, correos):
    crear_usuario_verificado(cliente, correos)
    existe = cliente.post("/auth/olvide", json={"email": EMAIL})
    no_existe = cliente.post("/auth/olvide", json={"email": "nadie@ejemplo.com"})
    assert existe.status_code == no_existe.status_code == 200
    assert existe.json() == no_existe.json()
    assert len(correos.enviados) == 2  # verificación + recuperación (nada para el inexistente)


def test_restablecer_invalida_los_refresh_tokens(cliente, correos):
    crear_usuario_verificado(cliente, correos)
    login(cliente)
    refresh_viejo = cliente.cookies["refresh_token"]

    cliente.post("/auth/olvide", json={"email": EMAIL})
    token = correos.ultimo_token()
    respuesta = cliente.post("/auth/restablecer", json={"token": token, "contrasena": "NuevaClave9"})
    assert respuesta.status_code == 200
    assert "cambiada" in correos.enviados[-1]["asunto"]

    assert refresh_con(cliente, refresh_viejo).status_code == 401
    assert login(cliente).status_code == 401
    assert login(cliente, contrasena="NuevaClave9").status_code == 200
    reuso = cliente.post("/auth/restablecer", json={"token": token, "contrasena": "OtraClave99"})
    assert reuso.status_code == 400


# --- Roles ---

def test_requiere_rol():
    solo_admin = requiere_rol("admin")
    with pytest.raises(HTTPException) as error:
        solo_admin(usuario=Usuario(rol="editor"))
    assert error.value.status_code == 403
    admin = Usuario(rol="admin")
    assert solo_admin(usuario=admin) is admin
