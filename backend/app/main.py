from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import obtener_config

config = obtener_config()

app = FastAPI(title="ManualIA", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.frontend_origin],  # solo el frontend
    allow_credentials=True,  # necesario para las cookies HttpOnly (Fase 1)
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/salud")
def salud() -> dict[str, str]:
    return {"estado": "ok"}
