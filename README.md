# ManualIA

> 🇪🇸 Generador de manuales de procesos (SOP) con IA y base de conocimiento consultable.
> 🇬🇧 AI-powered Standard Operating Procedure (SOP) generator with a searchable knowledge base.

**Stack:** Angular · FastAPI · PostgreSQL 16 + pgvector · Alembic · Google Apps Script · Gemini · Docker Compose

> ⚠️ Proyecto en construcción (Fase 1 lista: autenticación). Datos de ejemplo ficticios: "Inmobiliaria Valle Verde".

---

## 🇪🇸 Cómo correrlo

```bash
cp .env.example .env        # completa los valores
docker compose up --build   # API en http://localhost:8000 · BD en :5432
```

- Health check: `GET http://localhost:8000/salud` → `{"estado": "ok"}`
- Docs interactivas: `http://localhost:8000/docs`
- Las migraciones (Alembic) se aplican solas al arrancar la API.

- Sin `SMTP_USUARIO`/`SMTP_CONTRASENA_APP`, los correos (con su enlace) aparecen en `docker compose logs api`.
- Volver admin a un usuario: `docker compose exec api python -m app.crear_admin correo@ejemplo.com`

### Pruebas

Usan una BD Postgres aparte (`manualia_test`, se crea sola), un correo falso y un Turnstile falso:

```bash
docker compose exec api pytest -v
```

### Autenticación (hecha a mano)

| Endpoint | Qué hace |
|---|---|
| `POST /auth/registro` | Turnstile verificado en el servidor, contraseña con bcrypt, correo de verificación |
| `GET /auth/verificar?token=` | Token de un solo uso (solo su hash SHA-256 en la BD), vence en 24 h |
| `POST /auth/login` | Access JWT (15 min) + refresh (7 días) en cookies HttpOnly/Secure/SameSite=Strict; 5 intentos/min y bloqueo tras 10 fallos |
| `POST /auth/refresh` | Rota el refresh; si se reutiliza uno viejo, revoca todas las sesiones |
| `POST /auth/logout` | Revoca el refresh y borra cookies |
| `POST /auth/olvide` | Respuesta idéntica exista o no la cuenta; token de 30 min |
| `POST /auth/restablecer` | Cambia la contraseña, cierra todas las sesiones y avisa por correo |
| `GET /auth/yo` | Usuario actual |

## 🇬🇧 How to run

```bash
cp .env.example .env        # fill in the values
docker compose up --build   # API at http://localhost:8000 · DB at :5432
```

Health check: `GET /salud`. Migrations run automatically on API startup.

---

## Estructura / Structure

```
backend/        FastAPI + SQLAlchemy 2.0 + Alembic
frontend/       Angular (Fase 3)
apps-script/    Google Apps Script Web App (Fase 4)
docs/capturas/  Capturas de pantalla
```

## Hoja de ruta / Roadmap

- [x] Fase 0 — Repo, Docker Compose (API + pgvector), `.env.example`, Alembic
- [x] Fase 1 — Autenticación propia (bcrypt, JWT en cookies HttpOnly, verificación y recuperación por correo, Turnstile)
- [ ] Fase 2 — Generar SOP desde texto con IA
- [ ] Fase 3 — Frontend Angular
- [ ] Fase 4 — Publicar en Google Docs + correo vía Apps Script
- [ ] Fase 5 — Base de conocimiento (embeddings + RAG con citas)
- [ ] Fase 6 — Audio → transcripción
- [ ] Fase 7 — CI, capturas y video

## Limitaciones conocidas / Known limitations

- El access token sigue siendo válido hasta 15 min después de un logout o cambio de contraseña (es un JWT sin estado; se aceptó a cambio de no consultar la BD en cada petición).
- El bloqueo tras 10 fallos vive en memoria: funciona con un solo proceso; con varias réplicas haría falta Redis.
- El registro responde 409 si el correo ya existe (revela que la cuenta existe; "olvidé mi contraseña" sí lo oculta).
- Aún no hay reenvío del correo de verificación.
