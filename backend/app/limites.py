"""Límite de intentos: slowapi (por minuto) + bloqueo temporal tras muchos fallos."""
import threading
import time

from fastapi import Request
from slowapi import Limiter

from app.config import obtener_config


def ip_cliente(request: Request) -> str:
    """IP del cliente. Detrás de un proxy se toma la ÚLTIMA IP de X-Forwarded-For: es la que
    agregó el proxy. Las primeras las escribe el cliente y se pueden falsificar para saltarse
    los límites (por eso no se usa --proxy-headers de uvicorn, que con "*" toma la primera)."""
    if obtener_config().ip_desde_proxy:
        reenviada = request.headers.get("x-forwarded-for", "")
        ultima = reenviada.split(",")[-1].strip()
        if ultima:
            return ultima
    return request.client.host if request.client else "desconocida"


limiter = Limiter(key_func=ip_cliente)


class BloqueoPorFallos:
    """Bloquea una IP durante `segundos` después de `max_fallos` logins fallidos seguidos.

    Vive en memoria: sirve para un solo proceso. Con varias réplicas habría que usar Redis.
    """

    def __init__(self, max_fallos: int = 10, segundos: int = 15 * 60) -> None:
        self.max_fallos = max_fallos
        self.segundos = segundos
        self._fallos: dict[str, int] = {}
        self._bloqueado_hasta: dict[str, float] = {}
        self._candado = threading.Lock()

    def esta_bloqueado(self, clave: str) -> bool:
        with self._candado:
            hasta = self._bloqueado_hasta.get(clave)
            if hasta is None:
                return False
            if time.monotonic() < hasta:
                return True
            self._bloqueado_hasta.pop(clave, None)
            self._fallos.pop(clave, None)
            return False

    def registrar_fallo(self, clave: str) -> None:
        with self._candado:
            fallos = self._fallos.get(clave, 0) + 1
            self._fallos[clave] = fallos
            if fallos >= self.max_fallos:
                self._bloqueado_hasta[clave] = time.monotonic() + self.segundos

    def limpiar(self, clave: str) -> None:
        with self._candado:
            self._fallos.pop(clave, None)
            self._bloqueado_hasta.pop(clave, None)

    def reiniciar(self) -> None:
        with self._candado:
            self._fallos.clear()
            self._bloqueado_hasta.clear()


bloqueo = BloqueoPorFallos()
