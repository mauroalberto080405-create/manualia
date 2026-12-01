# Manual de uso de ManualIA

Guía para usar **https://manualia.onrender.com** de principio a fin.

> La página se mantiene despierta con un monitor que la visita cada 10 minutos. Si alguna vez ves la pantalla negra de Render ("Service waking up…"), espera ~1 minuto: está arrancando.

## Índice

1. [Qué es y cómo funciona](#1-qué-es-y-cómo-funciona)
2. [Roles: admin y editor](#2-roles-admin-y-editor)
3. [Tu cuenta](#3-tu-cuenta)
4. [La pantalla principal](#4-la-pantalla-principal)
5. [Crear un manual desde notas](#5-crear-un-manual-desde-notas)
6. [Crear un manual desde un audio](#6-crear-un-manual-desde-un-audio)
7. [Revisar y editar un borrador](#7-revisar-y-editar-un-borrador)
8. [Publicar en Google Docs](#8-publicar-en-google-docs-solo-admin)
9. [Preguntar a la base de conocimiento](#9-preguntar-a-la-base-de-conocimiento)
10. [Modo oscuro y celular](#10-modo-oscuro-y-celular)
11. [Administración (solo para ti)](#11-administración-solo-para-ti)
12. [Límites del plan gratuito](#12-límites-del-plan-gratuito)
13. [Problemas frecuentes](#13-problemas-frecuentes)
14. [Guion para una demo en vivo (5 minutos)](#14-guion-para-una-demo-en-vivo-5-minutos)

---

## 1. Qué es y cómo funciona

ManualIA convierte la forma en que alguien **explica un proceso** (escribiendo notas o grabando un audio) en un **manual de procedimiento (SOP)** ordenado: objetivo, responsables, pasos, advertencias y preguntas frecuentes.

```
Notas o audio  →  La IA redacta un BORRADOR  →  Una persona lo revisa y corrige
      →  El admin lo PUBLICA  →  Google Doc en Drive + correo al equipo
      →  Cualquiera puede PREGUNTARLE al chat y recibe la respuesta con su fuente
```

Ideas clave:
- **La IA nunca publica sola.** Todo nace como borrador y una persona lo revisa.
- **La IA no inventa.** Si a las notas les falta un dato (por ejemplo, cuánto tarda), lo marca como **"(por confirmar)"** para que lo completes tú.
- **El chat solo usa manuales publicados.** Los borradores no aparecen en sus respuestas.

## 2. Roles: admin y editor

| Puede… | Editor | Admin |
|---|:-:|:-:|
| Crear manuales (notas o audio) | ✅ | ✅ |
| Ver todos los manuales | ✅ | ✅ |
| Editar o borrar **sus propios borradores** | ✅ | ✅ |
| Editar o borrar **cualquier** manual (también publicados) | ❌ | ✅ |
| **Publicar** en Google Docs | ❌ | ✅ |
| Preguntar al chat | ✅ | ✅ |

- Toda cuenta nueva empieza como **editor**. Solo se vuelve admin con el comando de la [sección 11](#11-administración-solo-para-ti).
- Tu rol aparece arriba a la derecha, junto a tu nombre.
- Si un botón no aparece (por ejemplo **Publicar**), es porque tu rol no lo permite.

## 3. Tu cuenta

![Pantalla de inicio de sesión](capturas/01-login.png)

### Crear una cuenta
1. En el inicio de sesión, haz clic en **Crear cuenta**.
2. Llena **Nombre**, **Correo** y **Contraseña**. La contraseña necesita al menos **8 caracteres, una mayúscula y un número**; las reglas se ponen en verde al cumplirse.
3. Espera a que el recuadro de Cloudflare marque ✅ (comprueba que no eres un robot) y haz clic en **Crear cuenta**.
4. Revisa tu correo: llega **"Confirma tu correo · ManualIA"**. Haz clic en **Confirmar correo**. El enlace vence en **24 horas**. Si no lo ves, busca en *Spam*.
5. Ya puedes **iniciar sesión**.

### Iniciar y cerrar sesión
- **Entrar:** correo + contraseña + recuadro de Cloudflare ✅ → **Entrar**.
- **Salir:** ícono **↪** arriba a la derecha.
- La sesión se mantiene **7 días** aunque cierres el navegador. Se renueva sola mientras la usas.

### Olvidé mi contraseña
1. En el inicio de sesión → **¿Olvidaste tu contraseña?**
2. Escribe tu correo. Llega **"Restablece tu contraseña"**. El enlace vence en **30 minutos** y sirve **una sola vez**.
3. Elige la nueva contraseña.
4. Por seguridad, **se cierran todas tus sesiones abiertas** y te llega un aviso de "contraseña cambiada".

### Seguridad
- Tras **10 intentos fallidos** de inicio de sesión desde la misma conexión, el acceso se bloquea **15 minutos**.
- También hay un límite de intentos por minuto. Si ves *"Demasiados intentos. Espera un minuto y vuelve a probar."*, haz exactamente eso.

## 4. La pantalla principal

![Lista de manuales](capturas/02-manuales.png)

La barra superior tiene tres secciones:
- **Manuales:** la lista de todos los manuales.
- **Nuevo:** crear un manual.
- **Preguntar:** el chat.

En la lista de **Manuales**:
- **Buscador:** filtra por título u objetivo mientras escribes.
- **Todos los estados / Borradores / Publicados:** filtra por estado.
- **Chips de área** (Ventas, Administración…): aparecen cuando hay manuales de más de un área. Haz clic para filtrar.
- Cada tarjeta muestra título, área y estado. Haz clic en una tarjeta para abrir el manual.

## 5. Crear un manual desde notas

1. Haz clic en **Nuevo** (o **Nuevo manual**).
2. Quédate en la pestaña **Escribir notas**.
3. *(Opcional)* Escribe el **Área** (Ventas, Administración…). Si la dejas vacía, la IA la deduce.
4. En **Notas del proceso**, cuenta el proceso como se lo explicarías a alguien nuevo:
   - qué se hace y en qué orden;
   - quién lo hace;
   - qué cuidados hay que tener (lo que **nunca** se debe hacer);
   - cuánto tarda, si lo sabes.

   Escribe entre **30 y 20 000 caracteres**. No hace falta que esté ordenado: la IA lo ordena.
5. ¿Sin notas a mano? Debajo hay **ejemplos** listos (Anular una venta, Registrar un lead, Agendar una visita…). Un clic y se llenan.
6. Haz clic en **Generar con IA**. Verás *"La IA está redactando tu manual…"*. Suele tardar entre 10 y 60 segundos; en horas pico, hasta 1–2 minutos.
7. Se abre el **borrador**. Revísalo antes de hacer cualquier otra cosa (sección 7).

**Consejo:** cuanto más concretas las notas, mejor el manual. "Primero reviso el pago en el sistema y si está ok llamo al cliente" funciona mejor que "se revisa todo".

## 6. Crear un manual desde un audio

![Subir audio](capturas/05-subir-audio.png)

Ideal para quien sabe hacer el proceso pero no le gusta escribir: lo cuenta en voz alta y listo.

1. **Nuevo** → pestaña **Subir audio**.
2. **Arrastra** el archivo al recuadro o haz clic para elegirlo.
   - **Formatos:** MP3, M4A o WAV. Las notas de voz del celular suelen ser M4A.
   - **Límites:** hasta **10 MB** y **5 minutos**.
3. *(Opcional)* Escribe el **Área**.
4. Haz clic en **Transcribir y generar**. Verás la barra de subida y luego *"Transcribiendo el audio y redactando el manual…"*. Tarda más que con notas: 30 segundos a 2 minutos.
5. Se abre el borrador, igual que con notas.

Sobre la privacidad del audio:
- **El audio no se guarda**: solo se guarda el texto transcrito.
- La app revisa que el archivo sea de verdad un audio. Si le cambias la extensión a otro tipo de archivo, lo rechaza.

**Consejo para grabar:** habla en un lugar tranquilo, di los pasos en orden ("primero…, después…, al final…") y menciona quién hace cada cosa.

## 7. Revisar y editar un borrador

![Vista de un manual](capturas/03-manual.png)

### Ver el manual
La vista muestra, en orden:
- **Objetivo**;
- ficha con **Área**, **Alcance**, **Tiempo estimado** y fecha de **Actualizado**;
- **Responsables**;
- **Antes de empezar** (requisitos);
- **Pasos** numerados;
- **Advertencias** (resaltadas en amarillo);
- **Preguntas frecuentes**.

Arriba están los botones **Editar**, **Borrar** y **Publicar** (según tu rol) y, si ya está publicado, **Abrir en Google Docs**.

### Editar

![Editor](capturas/04-editor.png)

Haz clic en **Editar**. Puedes cambiar:

- **Datos generales:**
  - **Título:** entre 3 y 150 caracteres;
  - **Área**;
  - **Objetivo**;
  - **Alcance**;
  - **Tiempo estimado (min)**.
- **Responsables, Antes de empezar y Advertencias:** cada línea es un elemento. **+ Agregar** añade una línea; el ícono de quitar, a su derecha, la borra.
- **Pasos:**
  - cada uno tiene **Acción** (obligatoria), **Detalle** y **Responsable**;
  - **Reordenar:** arrastra el paso desde el ícono **⋮⋮** de la izquierda;
  - **Agregar:** botón **+ Agregar paso**;
  - **Quitar:** ícono de papelera del paso. Siempre debe quedar al menos uno.
- **Preguntas frecuentes:** pares de pregunta y respuesta. **+ Agregar pregunta** añade otra.

Busca todo lo que diga **"(por confirmar)"**: son datos que faltaban en las notas. Complétalos o bórralos.

Al terminar:
- **Guardar:** guarda los cambios. Sigue siendo borrador, o sigue publicado si ya lo estaba.
- **Guardar y publicar** (solo admin): guarda y publica en un solo paso.
- **Cancelar:** sale sin guardar.

Si algo queda en rojo, falta un campo obligatorio: título, área, objetivo o la acción de algún paso.

### Borrar
**Borrar** → confirma. **No se puede deshacer.** Si el manual estaba publicado, **el Google Doc no se borra de Drive**: hay que eliminarlo allá a mano si ya no se quiere.

## 8. Publicar en Google Docs (solo admin)

1. Abre el manual ya revisado → **Publicar** (o, desde el editor, **Guardar y publicar**).
2. Confirma el mensaje. Publicar tiene efectos fuera de la app:
   - se crea un **Google Doc con formato** en la carpeta de Drive **"Manuales – Valle Verde"**;
   - se comparte **solo lectura** con el equipo;
   - se envía un **correo "Nuevo manual publicado"** al equipo con el enlace.
3. Aparece **"Publicado: se creó el Google Doc y se avisó al equipo por correo"**. El estado cambia a **Publicado** y aparece el botón **Abrir en Google Docs**.
4. Desde ese momento, el manual **entra en la base de conocimiento** y el chat puede usarlo.

### Actualizar un manual ya publicado
- Si lo editas y solo haces **Guardar**, los cambios quedan en la app, pero **el Google Doc y el chat siguen con la versión anterior**.
- Para que todo se actualice, usa **Volver a publicar** (o **Guardar y publicar**). Así se actualiza **el mismo Google Doc** (no se crea otro), el equipo recibe un correo "Manual actualizado" y el chat aprende la versión nueva.

**¿Quién es "el equipo"?** Los correos de la propiedad **DESTINATARIOS** del Apps Script ([guía de Apps Script](apps-script.md)). Para agregar o quitar personas, cambia esa propiedad en *script.google.com → Configuración del proyecto → Propiedades del script*.

## 9. Preguntar a la base de conocimiento

![Chat con fuente](capturas/06-preguntar.png)

1. Haz clic en **Preguntar**.
2. Escribe la pregunta como se la harías a un compañero con experiencia. Por ejemplo, *"Un cliente se arrepintió de comprar el lote, ¿qué hago?"*. También puedes hacer clic en las preguntas de ejemplo.
   - **Enter:** enviar.
   - **Shift + Enter:** salto de línea.
3. Verás *"Buscando en los manuales…"* y luego la respuesta, con los pasos uno por línea.
4. Debajo aparece **Fuente:** con el manual del que salió la respuesta. Haz clic para abrirlo y comprobarla.

Qué saber:
- **Solo responde con manuales publicados.** Si nada se relaciona con tu pregunta, dice **"No encontré un manual sobre eso."** en vez de inventar.
- **Cada pregunta es independiente:** no recuerda las anteriores. Haz preguntas completas: en vez de "¿y después?", escribe "¿qué hago después de anular la venta?".
- En manuales largos puede resumir u omitir algún paso. Para el detalle completo, abre el manual de la **Fuente**.
- La conversación no se guarda: **se borra al recargar la página** y nadie más la ve.

## 10. Modo oscuro y celular

![Modo oscuro](capturas/07-modo-oscuro.png)

- **Modo oscuro / claro:** ícono de **luna / sol** arriba a la derecha. Tu navegador lo recuerda para la próxima vez.
- **Celular:** la página se adapta a pantallas pequeñas. Desde el celular puedes **subir notas de voz** directamente: elige el archivo M4A o MP3 desde *Subir audio*.

<img src="capturas/08-movil.png" alt="Vista en celular" width="260">

## 11. Administración (solo para ti)

### Hacer admin a otra persona
1. La persona crea su cuenta y confirma su correo.
2. En tu PC, con **Docker Desktop** abierto, abre PowerShell en la carpeta del proyecto. Reemplaza `TU_URL_DE_NEON` por lo que va después de `# NEON=` en tu `.env`, y el correo de la persona:

```powershell
docker compose run --rm -e DATABASE_URL="TU_URL_DE_NEON" api python -m app.crear_admin correo@persona.com
```

3. Debe responder `correo@persona.com ahora es admin`. La persona cierra sesión y vuelve a entrar.

### Cuenta de demostración para reclutadores
Si quieres que prueben **todo** (incluido publicar) sin darles tu cuenta:
1. Crea una cuenta nueva, por ejemplo con otro correo tuyo, y hazla admin con el comando de arriba.
2. Comparte ese correo y contraseña solo con quien lo necesite.
3. Recuerda que **publicar envía correos reales** a los DESTINATARIOS y crea Docs en tu Drive.

### Dónde mirar si algo falla
| Qué | Dónde |
|---|---|
| Errores de la app | [dashboard.render.com](https://dashboard.render.com) → **manualia** → **Logs** |
| Variables y claves | Render → **manualia** → **Environment** |
| Base de datos | [console.neon.tech](https://console.neon.tech) → **manualia** (tablas en **Tables**) |
| Publicación y correos | [script.google.com](https://script.google.com) → **ManualIA** → **Ejecuciones** |
| Anti-bots | [dash.cloudflare.com](https://dash.cloudflare.com) → **Turnstile** → **ManualIA** |
| Tests y CI | GitHub → **Actions** |

### Actualizar la página
Cada `git push` a `main` hace que Render vuelva a desplegar solo (1–6 minutos). Mientras tanto, la versión anterior sigue funcionando.

## 12. Límites del plan gratuito

| Límite | Detalle |
|---|---|
| Se duerme | Tras 15 min sin uso. Lo evita cron-job.org (visita `/api/salud` cada 10 min y avisa por correo si falla 3 veces) |
| IA (Gemini gratis) | En horas pico puede tardar 1–2 min o fallar: vuelve a intentarlo |
| Correos | ~100 destinatarios al día (cuenta personal de Google) |
| Base de datos | 0.5 GB en Neon: suficiente para miles de manuales |
| Audio | 10 MB y 5 minutos por archivo |

## 13. Problemas frecuentes

| Ves esto… | Qué hacer |
|---|---|
| La página tarda mucho en abrir | Se estaba "despertando". Espera ~1 min y recarga |
| "No pudimos verificar que no eres un bot" | Recarga la página (**Ctrl + F5**) y espera el ✅ de Cloudflare antes de enviar |
| No llega el correo de confirmación o recuperación | Revisa **Spam**. Si no está, espera unos minutos y vuelve a intentarlo |
| "El enlace es inválido, ya fue usado o venció" | Pide uno nuevo (recuperación) o regístrate de nuevo si pasaron más de 24 h |
| "Credenciales inválidas" | Revisa correo y contraseña. ¿Confirmaste el correo? Si no, no puedes entrar |
| Error al generar (502) o tarda demasiado | Gemini está saturado. Espera 1–2 minutos y vuelve a hacer clic en **Generar** |
| "Formato no soportado" al subir audio | Solo MP3, M4A o WAV. Convierte el archivo o grábalo de nuevo |
| No veo **Publicar** / **Editar** | Tu rol no lo permite (ver [sección 2](#2-roles-admin-y-editor)) |
| Error al publicar | Revisa **Ejecuciones** del Apps Script. Lo común es que la propiedad DESTINATARIOS esté vacía o mal escrita |
| El chat dice "No encontré un manual sobre eso" | No hay un manual **publicado** sobre el tema, o la pregunta es muy distinta. Reformúlala o publica el manual |
| El chat responde con información vieja | Editaste sin volver a publicar. Usa **Volver a publicar** |
| "Demasiados intentos. Espera un minuto…" | Superaste el límite por minuto. Espera un minuto |

## 14. Guion para una demo en vivo (5 minutos)

Útil para una entrevista. **Abre la página 2–3 minutos antes** para que esté despierta, y ten lista una nota de voz corta en el celular o la PC.

1. **(30 s) El problema:** "En muchas empresas los procesos viven en la cabeza de las personas. ManualIA los convierte en manuales claros y consultables."
2. **(1 min) Crear:** **Nuevo** → **Subir audio** → la nota de voz → **Transcribir y generar**. Mientras espera, explica que la IA solo redacta un borrador.
3. **(1 min) Revisar:** muestra un "(por confirmar)", corrígelo, arrastra un paso para reordenarlo y haz clic en **Guardar y publicar**.
4. **(1 min) Publicar:** **Abrir en Google Docs** → muestra el Doc con formato y el correo que llegó al equipo.
5. **(1 min) Preguntar:** en **Preguntar**, haz una pregunta sobre ese proceso → muestra la respuesta y haz clic en la **Fuente**.
6. **(30 s) Cierre técnico:** Angular, FastAPI, PostgreSQL con pgvector, Gemini y Apps Script. Autenticación propia con cookies seguras, tests y CI. El código está en GitHub.
