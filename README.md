# ManualIA

[![CI](https://github.com/mauroalberto080405-create/manualia/actions/workflows/ci.yml/badge.svg)](https://github.com/mauroalberto080405-create/manualia/actions/workflows/ci.yml)
![Angular](https://img.shields.io/badge/Angular-22-DD0031?logo=angular&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.13-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)
![Gemini](https://img.shields.io/badge/IA-Gemini-8E75B2?logo=googlegemini&logoColor=white)
![Apps Script](https://img.shields.io/badge/Google-Apps%20Script-4285F4?logo=google&logoColor=white)

> 🇪🇸 **Generador de manuales de procesos (SOP) con IA y base de conocimiento consultable.** Graba o escribe cómo se hace un proceso; la IA lo convierte en un manual claro, una persona lo revisa, se publica en Google Docs y el equipo puede preguntarle al chat "¿cómo anulo una venta?".
>
> 🇬🇧 **AI-powered Standard Operating Procedure (SOP) generator with a searchable knowledge base.** Record or type how a process works; AI turns it into a clear manual, a human reviews it, it gets published to Google Docs, and the team can ask the chat "how do I cancel a sale?".

### 🌐 Demo en vivo: **[manualia.onrender.com](https://manualia.onrender.com)**

<sub>🇪🇸 Plan gratuito: si nadie la usó en los últimos 15 min, la primera carga tarda ~1 min en despertar. · 🇬🇧 Free tier: the first load after 15 min idle takes ~1 min to wake up.</sub>

![Chat de la base de conocimiento respondiendo con su fuente](docs/capturas/06-preguntar.png)

**[🇪🇸 Español](#-español) · [🇬🇧 English](#-english)**

> Datos de ejemplo **ficticios**: la empresa "Inmobiliaria Valle Verde" no existe.

---

## 🇪🇸 Español

### El problema

En muchas empresas los procesos viven en la cabeza de una sola persona. Documentarlos toma tiempo, así que nadie lo hace, y cuando esa persona falta, nadie sabe cómo anular una venta o enviar el reporte semanal.

### La solución

1. Alguien **graba un audio** o **pega sus notas** explicando el proceso.
2. La IA lo convierte en un **SOP estructurado** (objetivo, responsables, pasos, advertencias, FAQ) y lo guarda como **borrador**.
3. Una persona lo **revisa y corrige**: la IA nunca publica sola.
4. Un admin lo **publica**: se crea un **Google Doc** con formato en Drive y se avisa al equipo por **correo** (Google Apps Script).
5. El manual entra a la **base de conocimiento**: cualquiera pregunta en el chat y la IA responde **solo con manuales publicados**, citando de cuál sacó la respuesta.

```mermaid
flowchart LR
    U["👤 Editor<br/>notas o audio"] --> API["FastAPI"]
    API -- "transcribir y redactar" --> G["Gemini"]
    API -- "borrador" --> DB[("PostgreSQL<br/>+ pgvector")]
    R["👤 Admin<br/>revisa y publica"] --> API
    API -- "fragmentos + embeddings" --> DB
    API -- "SOP en JSON" --> AS["Google Apps Script"]
    AS --> D["📄 Google Doc en Drive"]
    AS --> M["✉️ Correo al equipo"]
    Q["👥 Equipo<br/>pregunta en el chat"] --> API
    DB -- "5 fragmentos más cercanos" --> API
```

### Funcionalidades

- **Autenticación hecha a mano** (sin Firebase): registro con verificación por correo, login con JWT en cookies HttpOnly, refresh rotativo con detección de reutilización, recuperación de contraseña, roles `admin`/`editor`, Cloudflare Turnstile y límite de intentos.
- **SOP desde texto o audio** (MP3/M4A/WAV, ≤ 10 MB, ≤ 5 min) con salida JSON estructurada y validada.
- **Editor de borradores** con pasos reordenables (arrastrar y soltar).
- **Publicación en Google Workspace**: Google Doc con formato + correo al equipo; volver a publicar actualiza el mismo Doc.
- **Base de conocimiento (RAG)** con búsqueda semántica en pgvector y **citas verificadas**.
- **Interfaz** moderna con modo oscuro, responsive (375 px), skeletons y toasts.

### Capturas

| Lista de manuales | Manual publicado (vista de lectura) |
|---|---|
| ![Lista](docs/capturas/02-manuales.png) | ![Manual](docs/capturas/03-manual.png) |
| **Revisar y editar el borrador** | **Subir un audio** |
| ![Editor](docs/capturas/04-editor.png) | ![Audio](docs/capturas/05-subir-audio.png) |
| **Modo oscuro** | **Móvil (375 px)** |
| ![Oscuro](docs/capturas/07-modo-oscuro.png) | <img src="docs/capturas/08-movil.png" width="260" alt="Móvil"> |

### Stack

| Capa | Tecnología |
|---|---|
| Frontend | Angular 22 (standalone, signals, sin zone.js), Angular CDK, Vitest |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, slowapi, pytest |
| Base de datos | PostgreSQL 16 + **pgvector** (índice HNSW) |
| IA | Gemini: salida JSON estructurada, transcripción de audio y embeddings (`gemini-embedding-001`, 768 dims) |
| Google Workspace | Apps Script (DocumentApp, DriveApp, MailApp) publicado como Web App |
| Seguridad | bcrypt, JWT (PyJWT), Cloudflare Turnstile |
| Infra | Docker Compose, GitHub Actions |

### Cómo correrlo

**Requisitos:** Docker Desktop, Node 22+ y una clave de Gemini ([Google AI Studio](https://aistudio.google.com/apikey), plan gratuito).

```bash
cp .env.example .env          # completa JWT_SECRET y GEMINI_API_KEY (ver tabla)
docker compose up --build     # API en http://localhost:8000 · migraciones automáticas
```

En otra terminal:

```bash
cd frontend
npm install
npm start                     # http://localhost:4200
```

Crea una cuenta en `/registro`. Sin SMTP configurado, el enlace de verificación aparece en `docker compose logs api`. Para volverte admin:

```bash
docker compose exec api python -m app.crear_admin tu-correo@ejemplo.com
```

| Variable | Para qué | ¿Obligatoria? |
|---|---|---|
| `JWT_SECRET` | Firmar los tokens (mín. 32 caracteres) | Sí, la API no arranca sin ella |
| `GEMINI_API_KEY` | Generar SOP, transcribir, embeddings y chat | Para las funciones de IA |
| `GEMINI_MODELOS`, `GEMINI_MODELOS_TRANSCRIPCION` | Cadenas de modelos de respaldo | No (tienen valor por defecto) |
| `TURNSTILE_SECRET` | Verificación anti-bots (viene la clave de prueba de Cloudflare) | Sí |
| `SMTP_USUARIO`, `SMTP_CONTRASENA_APP` | Correos de verificación y recuperación por Gmail | No (sin ellos, van a los logs) |
| `APPS_SCRIPT_URL`, `APPS_SCRIPT_SECRETO` | Publicar en Google Docs | Para publicar · [guía paso a paso](docs/apps-script.md) |

### Despliegue

Gratis con **Neon** (Postgres + pgvector) y **Render**, como un solo servicio: el [`Dockerfile`](Dockerfile) de la raíz compila Angular y lo sirve junto a la API.

- Angular queda en `/` y la API en `/api`: al ser el mismo dominio, las cookies `SameSite=Strict` funcionan sin CORS.
- [`render.yaml`](render.yaml) crea el servicio con un clic.
- Como Render gratis bloquea SMTP, los correos de cuenta salen por la Web App de Apps Script.

Guía paso a paso: [docs/despliegue.md](docs/despliegue.md).

### Pruebas y CI

```bash
docker compose exec api pytest -q             # backend: 106 tests
cd frontend && npx ng test --watch=false      # frontend: 25 tests
```

- **Backend:** BD Postgres de pruebas aparte e **IA, correo, Turnstile y Apps Script falsos** detrás de `Protocol`s. Los tests vacían las claves reales del `.env` para no tocar nunca servicios reales.
- **Frontend:** `AuthService`, el interceptor de auth, la lista de manuales, el chat y las validaciones de audio.
- **GitHub Actions** en cada push: migraciones sobre una BD vacía + pytest (con Postgres/pgvector), tests y build de Angular, e imagen Docker.

### API

| Endpoint | Qué hace | Acceso |
|---|---|---|
| `POST /auth/registro` | Turnstile verificado en el servidor, bcrypt, correo de verificación | Público |
| `GET /auth/verificar?token=` | Token de un solo uso (solo su hash SHA-256 en la BD), vence en 24 h | Público |
| `POST /auth/login` | Access JWT (15 min) + refresh (7 días) en cookies HttpOnly/Secure/SameSite=Strict | Público |
| `POST /auth/refresh` | Rota el refresh; si se reutiliza uno viejo, revoca todas las sesiones | Cookie |
| `POST /auth/logout` | Revoca el refresh y borra las cookies | Cookie |
| `POST /auth/olvide` | Misma respuesta exista o no la cuenta; token de 30 min | Público |
| `POST /auth/restablecer` | Cambia la contraseña, cierra todas las sesiones y avisa por correo | Público |
| `GET /auth/yo` | Usuario actual | Logueado |
| `POST /manuales/desde-texto` | Notas → SOP en borrador | Editor/Admin |
| `POST /manuales/desde-audio` | Audio → transcripción → SOP en borrador | Editor/Admin |
| `GET /manuales?area=&estado=&q=` | Lista con filtros y búsqueda | Logueado |
| `GET · PUT · DELETE /manuales/{id}` | Ver, editar o borrar (el editor solo sus borradores) | Editor/Admin |
| `POST /manuales/{id}/publicar` | Indexa + Google Doc + correo → publicado | Admin |
| `POST /preguntar` | Pregunta a la base de conocimiento, con citas | Logueado |
| `GET /salud` | Health check | Público |

Documentación interactiva: http://localhost:8000/docs

### Decisiones técnicas

- **Tokens en cookies HttpOnly, no en localStorage:** un XSS no puede leerlos. `SameSite=Strict` bloquea CSRF. El frontend solo sabe *quién* es el usuario.
- **Tokens de correo hasheados (SHA-256), de un solo uso y con vencimiento:** si se filtra la BD, los enlaces no sirven. `SELECT … FOR UPDATE` evita que dos peticiones usen el mismo token a la vez.
- **IA intercambiable (`Protocol`):** Gemini en producción, implementaciones falsas en los tests. Los tests son rápidos, gratis y deterministas.
- **La IA nunca publica sola:** todo SOP nace como borrador; el prompt prohíbe inventar y obliga a escribir `(por confirmar)`.
- **Resiliencia ante la IA externa:** reintentos para 503/429, timeouts, y una cadena de modelos de respaldo. Transcribir usa primero el modelo ligero.
- **RAG con tres capas contra alucinaciones:** umbral de distancia calibrado (si nada es relevante, ni se llama al modelo), prompt que obliga a responder solo con los fragmentos, y citas filtradas en el backend.
- **Indexar + publicar en una sola transacción:** si falla Google, no quedan fragmentos a medias.
- **Audio validado por sus bytes, no por su extensión**, y nunca se guarda: solo su transcripción.
- **Apps Script protegido con secreto compartido** en *Script Properties*, comparado en tiempo constante; el Doc se comparte solo lectura con el equipo.

### Limitaciones conocidas

- El access token sigue siendo válido hasta 15 min después de un logout o cambio de contraseña (JWT sin estado, a cambio de no consultar la BD en cada petición).
- El bloqueo tras 10 fallos de login vive en memoria: sirve para un solo proceso; con varias réplicas haría falta Redis.
- El registro responde 409 si el correo ya existe (revela que la cuenta existe; "olvidé mi contraseña" sí lo oculta). Aún no hay reenvío del correo de verificación.
- Gemini (plan gratuito) a veces está saturado: en horas pico, generar un SOP o transcribir puede tardar 1–2 minutos o fallar con 502 (se puede reintentar).
- Las llamadas a la IA y a Apps Script son síncronas: el usuario espera. Con más tráfico convendría una cola de tareas.
- La base de conocimiento refleja la **última versión publicada**; editar un manual publicado sin volver a publicarlo no actualiza el chat ni el Doc.
- El chat recupera 5 fragmentos: en manuales largos puede omitir algún paso (pasó en pruebas con un manual de 5 pasos). El umbral de relevancia (0.33) se calibró con pocas preguntas.
- El historial del chat vive solo en el navegador y cada pregunta se responde sin contexto de las anteriores.
- La transcripción se probó con WAV; MP3 y M4A se validan en el servidor pero no se probaron con Gemini real.
- El despliegue usa por defecto las claves de **prueba** de Turnstile (siempre aprueban) hasta configurar las reales ([paso 5](docs/despliegue.md#paso-5-opcional--turnstile-real)).
- En el plan gratis, Render duerme el servicio tras 15 min sin uso: la primera visita tarda ~30–60 s.
- La Web App de Apps Script acepta peticiones anónimas (llamada servidor a servidor sin OAuth): la protege el secreto compartido. Envía correos desde la cuenta de quien la despliega (~100/día en una cuenta personal).

### Estructura

```
backend/        FastAPI · app/ (rutas, ia/, integraciones/, conocimiento, audio) · alembic/ · tests/
frontend/       Angular · core/ (auth, interceptor, servicios) · paginas/ · compartido/
apps-script/    Code.gs + appsscript.json (Web App de Google)
docs/           Guía de Apps Script, guía de despliegue y capturas
.github/        CI con GitHub Actions
```

---

## 🇬🇧 English

### The problem

In many companies, processes live in one person's head. Documenting them takes time, so nobody does it — and when that person is away, nobody knows how to cancel a sale or send the weekly report.

### The solution

1. Someone **records an audio** or **pastes notes** describing the process.
2. AI turns it into a **structured SOP** (goal, owners, steps, warnings, FAQ), saved as a **draft**.
3. A person **reviews and edits** it — the AI never publishes on its own.
4. An admin **publishes** it: a formatted **Google Doc** is created in Drive and the team is notified by **email** (Google Apps Script).
5. The manual joins the **knowledge base**: anyone can ask the chat, and the AI answers **only from published manuals**, citing its sources.

See the diagram and screenshots in the Spanish section above.

### Features

- **Hand-rolled authentication** (no Firebase): email verification, JWT in HttpOnly cookies, rotating refresh tokens with reuse detection, password reset, `admin`/`editor` roles, Cloudflare Turnstile and rate limiting.
- **SOP from text or audio** (MP3/M4A/WAV, ≤ 10 MB, ≤ 5 min) with validated structured JSON output.
- **Draft editor** with drag-and-drop step reordering.
- **Google Workspace publishing**: formatted Google Doc + team email; republishing updates the same Doc.
- **Knowledge base (RAG)** with semantic search on pgvector and **verified citations**.
- Modern UI with dark mode, responsive down to 375 px, skeletons and toasts.

### Tech stack

Angular 22 (standalone, signals, zoneless) · FastAPI · Pydantic v2 · SQLAlchemy 2.0 · Alembic · PostgreSQL 16 + pgvector (HNSW) · Gemini (structured output, audio transcription, embeddings) · Google Apps Script · Docker Compose · GitHub Actions · pytest · Vitest.

### Run it locally

```bash
cp .env.example .env          # set JWT_SECRET and GEMINI_API_KEY
docker compose up --build     # API at http://localhost:8000 (migrations run automatically)
cd frontend && npm install && npm start   # http://localhost:4200
```

Sign up at `/registro` (without SMTP, the verification link is printed in `docker compose logs api`), then make yourself admin with `docker compose exec api python -m app.crear_admin you@example.com`. Publishing to Google Docs requires deploying the Apps Script: see the [step-by-step guide](docs/apps-script.md) (Spanish).

### Deployment

Free on **Neon** (Postgres + pgvector) and **Render** as a single service. The root [`Dockerfile`](Dockerfile) builds Angular and serves it next to the API: the SPA lives at `/` and the API at `/api`. Being same-origin, the `SameSite=Strict` cookies work without CORS. [`render.yaml`](render.yaml) is a one-click blueprint. Since Render's free plan blocks SMTP, account emails are sent through the Apps Script Web App. Step-by-step guide (Spanish): [docs/despliegue.md](docs/despliegue.md).

### Tests & CI

`docker compose exec api pytest -q` (106 backend tests) and `cd frontend && npx ng test --watch=false` (25 frontend tests). Tests use fake AI, email, Turnstile and Apps Script implementations behind `Protocol`s, and clear real keys so they never hit real services. GitHub Actions runs migrations on an empty database, pytest against Postgres/pgvector, Angular tests and build, and a Docker image build on every push.

### Key decisions

- **Tokens in HttpOnly cookies**, not localStorage: XSS can't read them; `SameSite=Strict` blocks CSRF.
- **Email tokens are hashed (SHA-256), single-use and expiring**; `SELECT … FOR UPDATE` prevents double use.
- **Swappable AI behind `Protocol`s**: Gemini in production, deterministic fakes in tests.
- **Human in the loop**: every SOP starts as a draft; the prompt forbids inventing facts and requires `(por confirmar)` for missing data.
- **Resilience**: retries on 503/429, timeouts and a fallback model chain (a lighter model goes first for transcription).
- **Three layers against RAG hallucinations**: a calibrated distance threshold (no relevant chunk → no model call), a grounded-only prompt, and backend-filtered citations.
- **Index + publish in a single transaction**; audio is validated by its magic bytes and never stored.

### Known limitations

Stateless JWTs stay valid up to 15 min after logout; login lockout is in-memory (single process); AI and Apps Script calls are synchronous and the free Gemini tier is sometimes overloaded (1–2 min or a retryable 502); the knowledge base reflects the last published version; retrieval uses 5 chunks, so long manuals may miss a step; transcription was tested with WAV only; the free Render plan sleeps after 15 min idle (first visit takes ~30–60 s). Full list in the Spanish section.

---

<sub>Proyecto de portafolio · Portfolio project — Mauro Contreras.</sub>
