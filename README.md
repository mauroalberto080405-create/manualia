# ManualIA

> 🇪🇸 Generador de manuales de procesos (SOP) con IA y base de conocimiento consultable.
> 🇬🇧 AI-powered Standard Operating Procedure (SOP) generator with a searchable knowledge base.

**Stack:** Angular · FastAPI · PostgreSQL 16 + pgvector · Alembic · Google Apps Script · Gemini · Docker Compose

> ⚠️ Proyecto en construcción (Fase 0). Datos de ejemplo ficticios: "Inmobiliaria Valle Verde".

---

## 🇪🇸 Cómo correrlo

```bash
cp .env.example .env        # completa los valores
docker compose up --build   # API en http://localhost:8000 · BD en :5432
```

- Health check: `GET http://localhost:8000/salud` → `{"estado": "ok"}`
- Docs interactivas: `http://localhost:8000/docs`
- Las migraciones (Alembic) se aplican solas al arrancar la API.

### Pruebas

```bash
cd backend
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
```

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
- [ ] Fase 1 — Autenticación propia (bcrypt, JWT en cookies HttpOnly, verificación y recuperación por correo, Turnstile)
- [ ] Fase 2 — Generar SOP desde texto con IA
- [ ] Fase 3 — Frontend Angular
- [ ] Fase 4 — Publicar en Google Docs + correo vía Apps Script
- [ ] Fase 5 — Base de conocimiento (embeddings + RAG con citas)
- [ ] Fase 6 — Audio → transcripción
- [ ] Fase 7 — CI, capturas y video

## Limitaciones conocidas / Known limitations

- Fase 0: solo existe el endpoint `/salud` y el esquema de BD.
