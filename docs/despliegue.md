# Despliegue gratis: Neon + Render

ManualIA se despliega como **un solo servicio**: la imagen `Dockerfile` (raíz del repo) compila Angular y lo sirve junto con la API.

```
https://manualia.onrender.com/          → Angular
https://manualia.onrender.com/api/...   → FastAPI
```

Así el frontend y la API están en el **mismo dominio**. Las cookies `HttpOnly` + `SameSite=Strict` funcionan sin CORS, sin proxys y sin debilitar la seguridad.

| Pieza | Servicio | Costo |
|---|---|---|
| Base de datos (Postgres + pgvector) | [Neon](https://neon.tech) | Gratis (0.5 GB) |
| App (Angular + API) | [Render](https://render.com) | Gratis (se duerme tras 15 min sin uso) |
| Google Docs + correos | Apps Script (ya desplegado) | Gratis (~100 correos/día) |

> **Correos:** el plan gratis de Render bloquea los puertos SMTP. Por eso los correos de verificación y recuperación salen por la misma Web App de Apps Script (`CORREO_VIA_APPS_SCRIPT=true`).

---

## Paso 1 · Actualizar el Apps Script (para que envíe los correos de cuenta)

El `Code.gs` ahora acepta una acción nueva, `"correo"`. Hay que pegar el código nuevo y publicar una **nueva versión** de la misma implementación, para que la URL no cambie.

1. Abre tu proyecto en [script.google.com](https://script.google.com) (el proyecto **ManualIA**).
2. Abre `Code.gs`, borra todo y pega el contenido de [`apps-script/Code.gs`](../apps-script/Code.gs) de este repo. Guarda (💾 o `Ctrl + S`).
3. Arriba a la derecha: **Implementar → Administrar implementaciones**.
4. Selecciona tu implementación (la de tipo *Aplicación web*) y haz clic en el **lápiz ✏️ (Editar)**.
5. En **Versión** elige **"Nueva versión"** y haz clic en **Implementar**.
6. La URL `/exec` **sigue siendo la misma**: no hay que cambiar nada más.

## Paso 2 · Crear la base de datos en Neon

1. Entra a [neon.tech](https://neon.tech) → **Sign up** (puedes usar tu cuenta de Google o GitHub).
2. Crea un proyecto:
   - **Project name:** `manualia`
   - **Postgres version:** 16 o la que venga por defecto
   - **Region:** la más cercana a la región que elegirás en Render (por ejemplo *AWS US East (N. Virginia)*)
3. En el panel del proyecto, haz clic en **Connect**. Copia la **connection string**. Se ve así:
   ```
   postgresql://usuario:contraseña@ep-xxxx.us-east-1.aws.neon.tech/neondb?sslmode=require
   ```
   Guárdala: es tu `DATABASE_URL`. **No la compartas ni la subas a GitHub.**

No hace falta activar pgvector a mano: la primera migración ejecuta `create extension if not exists vector`.

## Paso 3 · Crear el servicio en Render

1. Entra a [render.com](https://render.com) → **Get Started** → regístrate **con GitHub**.
2. En el Dashboard: **New + → Blueprint**.
3. Conecta tu cuenta de GitHub si te lo pide y elige el repositorio **`manualia`**. Render lee el archivo [`render.yaml`](../render.yaml).
4. Render te pedirá los valores secretos. Pega los mismos de tu `.env` local:

   | Variable | Valor |
   |---|---|
   | `DATABASE_URL` | La connection string de Neon (Paso 2) |
   | `GEMINI_API_KEY` | Tu clave de Gemini (`AIza...`) |
   | `APPS_SCRIPT_URL` | La URL `/exec` de tu Web App |
   | `APPS_SCRIPT_SECRETO` | El mismo secreto que tienes en *Propiedades del script* |

   `JWT_SECRET` lo genera Render solo, y el resto ya viene en el blueprint.
5. Haz clic en **Apply** / **Deploy Blueprint**. La primera compilación tarda unos **5–10 minutos**: compila Angular, instala Python y aplica las migraciones en Neon.
6. Cuando el servicio diga **Live**, abre la URL que muestra Render (algo como `https://manualia.onrender.com` o `https://manualia-xxxx.onrender.com`).

La app usa esa URL sola para los enlaces de los correos (variable `RENDER_EXTERNAL_URL`). Cada `git push` a `main` vuelve a desplegar automáticamente.

## Paso 4 · Crear tu cuenta y volverte admin

1. En tu URL de Render ve a **Crear cuenta**, regístrate con tu correo real y confirma el correo que te llega.
2. Para volverte **admin** (poder publicar en Google Docs), ejecuta esto **en tu PC**, dentro de la carpeta del proyecto. Reemplaza la URL de Neon y tu correo:

   ```powershell
   docker compose run --rm -e DATABASE_URL="postgresql://...neon.tech/neondb?sslmode=require" api python -m app.crear_admin tu-correo@gmail.com
   ```

   Debe responder `tu-correo@gmail.com ahora es admin`. Cierra sesión y vuelve a entrar para que se aplique el rol.

## Paso 5 · Turnstile real

En desarrollo se usa la **clave de prueba** de Cloudflare, que siempre aprueba y muestra el aviso "Solo para pruebas". En producción se usa un widget real:

1. En [dash.cloudflare.com](https://dash.cloudflare.com) → **Application security → Turnstile → Add widget**:
   - **Widget name:** `ManualIA`
   - **Hostname:** el de Render (`manualia.onrender.com`)
   - **Widget mode:** Managed
   - **Pre-clearance:** No
2. La **Site Key** (pública) va en `frontend/src/app/core/config.ts`, en el valor de producción de `TURNSTILE_SITE_KEY`.
3. La **Secret Key** va solo en Render → **Environment** → `TURNSTILE_SECRET` → **Save, rebuild, and deploy**.

Si cambias de dominio, agrega el nuevo hostname al widget en Cloudflare.

---

## Qué esperar del plan gratis

- **Se duerme tras 15 minutos sin visitas:** la primera visita tardaría ~30–60 s en despertar. Para evitarlo:
  1. Crea una cuenta en [cron-job.org](https://cron-job.org) → **Crear cronjob**.
  2. **URL:** `https://manualia.onrender.com/api/salud`; **Cada 10 minutos**.
  3. En *Notificaciones*, activa "cuando falle" con **3** fallos.

  `/api/salud` no consulta la base de datos, así que Neon sigue durmiendo cuando nadie usa la app. Las 750 h/mes gratis de Render alcanzan para tenerlo encendido todo el mes.
- **Gemini gratis a veces se satura:** generar o transcribir puede tardar 1–2 minutos o fallar con 502. Se puede reintentar.
- **Neon suspende la base de datos** si no se usa. Despierta sola en ~1 s con la primera consulta.
- **Correos:** Apps Script permite ~100 destinatarios al día en una cuenta personal.

## Si algo falla

| Síntoma | Causa probable |
|---|---|
| El deploy falla en `alembic upgrade head` | `DATABASE_URL` mal copiada (revisa que termine en `?sslmode=require`) |
| La API responde 503 al generar | Falta `GEMINI_API_KEY` en *Environment* |
| No llega el correo de verificación | El Apps Script no tiene la **nueva versión** (Paso 1), o mira **Logs** en Render |
| "No pudimos verificar que no eres un bot" | La site key y la secret key de Turnstile no son del mismo widget |
