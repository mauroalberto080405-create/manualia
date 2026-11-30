"""Convierte en admin a un usuario ya registrado.

Uso:  docker compose exec api python -m app.crear_admin correo@ejemplo.com
"""
import sys

from sqlalchemy import select

from app.db import SesionLocal
from app.modelos import Usuario


def main(email: str) -> int:
    with SesionLocal() as sesion:
        usuario = sesion.scalar(select(Usuario).where(Usuario.email == email.lower()))
        if usuario is None:
            print(f"No existe un usuario con el correo {email}")
            return 1
        usuario.rol = "admin"
        sesion.commit()
        print(f"{usuario.email} ahora es admin")
        return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
