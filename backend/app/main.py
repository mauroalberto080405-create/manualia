from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import obtener_config
from app.limites import limiter
from app.rutas import auth, manuales, preguntar

config = obtener_config()

app = FastAPI(title="ManualIA", version="0.2.0")

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.frontend_origin],  # solo el frontend
    allow_credentials=True,  # necesario para enviar las cookies HttpOnly
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(manuales.router)
app.include_router(preguntar.router)


@app.get("/salud")
def salud() -> dict[str, str]:
    return {"estado": "ok"}
