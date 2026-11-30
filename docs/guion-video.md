# Guion del video de demo (60–90 s)

**Antes de grabar**
- `docker compose up -d` y `npm start` (en `frontend/`). Inicia sesión como **admin**.
- Ten listo un audio corto (30–60 s) explicando un proceso, por ejemplo "cómo enviar el reporte semanal".
- Abre en pestañas: la app, tu carpeta **"Manuales – Valle Verde"** en Drive y tu Gmail.
- Graba en un horario tranquilo: si Gemini está saturado, generar puede tardar. Si tarda, corta esa espera en la edición.
- Herramienta: Win + Alt + R (Xbox Game Bar) u OBS. Resolución 1280×720 o 1920×1080.

| Tiempo | En pantalla | Qué decir (voz en off) |
|---|---|---|
| 0–8 s | Lista de manuales | "ManualIA convierte la forma en que tu equipo explica un proceso en un manual claro y consultable." |
| 8–22 s | Nuevo manual → **Subir audio** → arrastrar el archivo → "Transcribir y generar" | "Grabo cómo se hace un proceso y lo subo. La IA lo transcribe y lo convierte en un manual con pasos, responsables y advertencias." |
| 22–35 s | Editor del borrador: corregir un detalle y reordenar un paso arrastrándolo | "Siempre nace como borrador: una persona lo revisa antes de publicarlo. La IA no inventa; lo que falta queda marcado como 'por confirmar'." |
| 35–45 s | **Guardar y publicar** → aviso de éxito → "Abrir en Google Docs" | "Al publicar, Google Apps Script crea el documento con formato en Drive…" |
| 45–55 s | Pestaña de Drive con el Doc, luego Gmail con el correo "Nuevo manual publicado" | "…y avisa al equipo por correo con el enlace." |
| 55–75 s | **Preguntar** → "Un cliente se arrepintió de comprar el lote, ¿qué hago?" → respuesta con el chip de la fuente | "Cualquiera puede preguntar en lenguaje natural. La IA responde solo con los manuales publicados y dice de cuál sacó la respuesta." |
| 75–85 s | Clic en el chip → abre el manual citado. Cerrar con el README en GitHub | "Hecho con Angular, FastAPI, PostgreSQL con pgvector, Gemini y Google Apps Script. El código está en mi GitHub." |

**Consejos**
- Sube el video a YouTube como **"No listado"** o a Google Drive y pon el enlace en el README y en tu mensaje a la empresa.
- Muestra el modo oscuro un segundo si te sobra tiempo: se nota el cuidado en la interfaz.
