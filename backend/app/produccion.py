"""Punto de entrada en producción: un solo servicio que sirve Angular y la API.

- `/api/...` → la API de FastAPI (app.main), montada como sub-aplicación.
- Todo lo demás → el build de Angular; las rutas que no son archivos devuelven index.html
  (la SPA resuelve /manuales/123, /preguntar, etc. en el navegador).

Al ser el mismo dominio, las cookies SameSite=Strict funcionan sin CORS ni proxys externos.
Uso: uvicorn app.produccion:app   (en desarrollo se sigue usando app.main:app)
"""
import re
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse

from app.config import obtener_config
from app.main import app as api

# Angular pone un hash en el nombre (main-ABCD1234.js): esos archivos nunca cambian.
PATRON_CON_HASH = re.compile(r"-[A-Z0-9]{8}\.(js|css)$")
CABECERAS_SEGURIDAD = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}


def crear_app(carpeta_frontend: Path, prefijo_api: str = "/api") -> FastAPI:
    raiz = carpeta_frontend.resolve()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def cabeceras_de_seguridad(request: Request, siguiente):
        respuesta = await siguiente(request)
        for nombre, valor in CABECERAS_SEGURIDAD.items():
            respuesta.headers.setdefault(nombre, valor)
        return respuesta

    app.mount(prefijo_api, api)  # se registra primero: /api/... nunca cae en la SPA

    # HEAD también: los monitores de disponibilidad (y Render) lo usan para ver si el sitio vive.
    @app.api_route("/{ruta:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend(ruta: str):
        archivo = (raiz / ruta).resolve()
        if ruta and archivo.is_file() and archivo.is_relative_to(raiz):  # evita ../ fuera de la carpeta
            cache = "public, max-age=31536000, immutable" if PATRON_CON_HASH.search(archivo.name) else "no-cache"
            return FileResponse(archivo, headers={"Cache-Control": cache})
        indice = raiz / "index.html"
        if not indice.is_file():
            return PlainTextResponse("Falta el build del frontend", status_code=503)
        return FileResponse(indice, headers={"Cache-Control": "no-cache"})

    return app


_cfg = obtener_config()
app = crear_app(Path(_cfg.carpeta_frontend), _cfg.api_prefijo or "/api")
