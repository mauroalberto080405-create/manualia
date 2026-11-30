import hashlib
import uuid
from datetime import timedelta

import jwt
import pytest

from app.seguridad import (
    ALGORITMO_JWT,
    ahora,
    crear_access_token,
    crear_token,
    decodificar_access_token,
    hashear_contrasena,
    verificar_contrasena,
)


def test_token_solo_guarda_el_hash():
    token, hash_token = crear_token()
    assert hash_token == hashlib.sha256(token.encode()).hexdigest()
    assert token not in hash_token


def test_bcrypt_verifica_y_rechaza():
    hash_ = hashear_contrasena("Secreta123")
    assert hash_ != "Secreta123"
    assert verificar_contrasena("Secreta123", hash_)
    assert not verificar_contrasena("Otra1234", hash_)


def test_access_token_valido():
    usuario_id = uuid.uuid4()
    payload = decodificar_access_token(crear_access_token(usuario_id, "editor"))
    assert payload["sub"] == str(usuario_id)
    assert payload["rol"] == "editor"


def test_access_token_vencido():
    from app.config import obtener_config

    vencido = jwt.encode(
        {"sub": str(uuid.uuid4()), "tipo": "access", "exp": ahora() - timedelta(seconds=1)},
        obtener_config().jwt_secret,
        algorithm=ALGORITMO_JWT,
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decodificar_access_token(vencido)


def test_access_token_con_otra_firma():
    falso = jwt.encode({"sub": "x", "tipo": "access"}, "otro-secreto-de-un-atacante-0123456789", algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decodificar_access_token(falso)
