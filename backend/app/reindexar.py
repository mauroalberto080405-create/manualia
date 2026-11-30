"""Vuelve a indexar todos los manuales PUBLICADOS en la base de conocimiento.

Úsalo si cambias el modelo de embeddings (GEMINI_MODELO_EMBEDDINGS) o si hay manuales
publicados antes de que existiera la búsqueda.

Uso:  docker compose exec api python -m app.reindexar
"""
import sys

from sqlalchemy import select

from app.conocimiento import indexar
from app.db import SesionLocal
from app.ia import ErrorIA, obtener_embeddings
from app.modelos import Manual


def main() -> int:
    embeddings = obtener_embeddings()
    with SesionLocal() as sesion:
        publicados = sesion.scalars(select(Manual).where(Manual.estado == "publicado")).all()
        if not publicados:
            print("No hay manuales publicados.")
            return 0
        for manual in publicados:
            try:
                total = indexar(sesion, manual, embeddings)
                sesion.commit()
                print(f"✓ {manual.titulo}: {total} fragmentos")
            except ErrorIA as error:
                sesion.rollback()
                print(f"✗ {manual.titulo}: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
