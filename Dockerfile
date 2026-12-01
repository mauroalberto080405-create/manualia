# Imagen de PRODUCCIÓN: un solo servicio con Angular (en "/") y la API (en "/api").
# Para desarrollo se sigue usando backend/Dockerfile con docker compose.

# --- 1) Build de Angular ---
FROM node:24-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# La site key de Turnstile de producción ya está en src/app/core/config.ts (es pública).
RUN npx ng build

# --- 2) API + archivos estáticos ---
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    API_PREFIJO=/api \
    CARPETA_FRONTEND=/app/static \
    IP_DESDE_PROXY=true \
    COOKIE_SECURE=true \
    ENTORNO=produccion
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=frontend /frontend/dist/manualia/browser ./static
RUN useradd --create-home manualia && chown -R manualia /app
USER manualia
EXPOSE 8000
# Render define PORT; las migraciones se aplican en cada arranque (son idempotentes).
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.produccion:app --host 0.0.0.0 --port ${PORT:-8000}"]
