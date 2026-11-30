# Desplegar el Apps Script (publicar en Google Docs + correo)

Esta guía conecta ManualIA con **tu** Google Drive y Gmail. Toma unos 10 minutos y se hace una sola vez.

**Qué hace el script:** cuando un admin pulsa **Publicar**, el backend le envía el SOP; el script crea un Google Doc con formato en la carpeta **"Manuales – Valle Verde"**, lo comparte (solo lectura) con el equipo y le envía un correo con el enlace.

> El código está en [`apps-script/Code.gs`](../apps-script/Code.gs). El secreto **no** va en el código: va en las *propiedades del script*.

---

## Parte A — Crear el proyecto

1. Entra a **https://script.google.com** con tu cuenta de Google.
2. Haz clic en **"Proyecto nuevo"** (arriba a la izquierda).
3. Arriba, donde dice **"Proyecto sin título"**, haz clic y ponle de nombre: `ManualIA`.

## Parte B — Pegar el código

4. A la izquierda verás el archivo **`Código.gs`**. Ábrelo y **borra todo** lo que tenga.
5. Abre en VS Code el archivo `apps-script/Code.gs` de tu proyecto, copia **todo** (`Ctrl+A`, `Ctrl+C`) y pégalo en el editor de Apps Script (`Ctrl+V`).
6. Guarda con `Ctrl+S` (o el ícono de disquete 💾).

**Manifiesto (opcional pero recomendado):**

7. Haz clic en el engranaje ⚙️ **"Configuración del proyecto"** (barra izquierda).
8. Marca la casilla **"Mostrar el archivo de manifiesto `appsscript.json` en el editor"**.
9. Vuelve al editor (ícono `< >`), abre `appsscript.json`, reemplaza su contenido por el de `apps-script/appsscript.json` y guarda.
   Esto fija la zona horaria (Lima) y la configuración de la Web App.

## Parte C — Configurar las propiedades (aquí va el secreto)

10. Ve otra vez a ⚙️ **"Configuración del proyecto"** y baja hasta **"Propiedades de la secuencia de comandos"**.
11. Haz clic en **"Añadir propiedad de la secuencia de comandos"** y crea estas dos:

| Propiedad | Valor |
|---|---|
| `SECRETO` | Abre tu archivo `.env`, busca la línea `APPS_SCRIPT_SECRETO=` y copia **solo** lo que está después del `=` |
| `DESTINATARIOS` | Los correos del equipo separados por coma. Para la demo, pon tu propio correo |

12. Haz clic en **"Guardar propiedades de la secuencia de comandos"**.

> ⚠️ El `SECRETO` tiene que ser **idéntico** en los dos lados (sin espacios ni comillas). Si no coincide, el script responde "No autorizado".

## Parte D — Dar permisos (una sola vez)

13. En el editor, arriba, al lado del botón **▶ Ejecutar**, hay un desplegable con nombres de funciones. Elige **`autorizar`**.
14. Haz clic en **▶ Ejecutar**.
15. Aparece **"Se necesita autorización"** → **"Revisar permisos"** → elige tu cuenta.
16. Google mostrará **"Google no ha verificado esta aplicación"**. Es normal: la app es tuya y no está publicada.
    Haz clic en **"Configuración avanzada"** → **"Ir a ManualIA (no seguro)"** → **"Permitir"**.
17. Abajo, en el **registro de ejecución**, deberías ver algo así:
    ```
    Carpeta lista: Manuales – Valle Verde (https://drive.google.com/...)
    Correos que aún puedes enviar hoy: 100
    Destinatarios configurados: tu-correo@gmail.com
    Secreto configurado: sí
    ```
    Si dice `Secreto configurado: NO` o falla por `DESTINATARIOS`, revisa la Parte C.

**Permisos que pide y por qué:** Documentos (crear el Doc), Drive (moverlo a la carpeta y compartirlo con el equipo) y enviar correos (avisar al equipo). Nada más.

## Parte E — Publicar como Web App

18. Arriba a la derecha: **"Implementar"** → **"Nueva implementación"**.
19. Haz clic en el engranaje ⚙️ junto a "Seleccionar tipo" y elige **"Aplicación web"**.
20. Completa:
    - **Descripción:** `ManualIA v1`
    - **Ejecutar como:** **Yo** (el Doc se crea en tu Drive y el correo sale de tu Gmail)
    - **Quién tiene acceso:** **Cualquier persona**
21. Haz clic en **"Implementar"** y copia la **URL de la aplicación web**. Termina en `/exec`:
    ```
    https://script.google.com/macros/s/AKfy.............../exec
    ```

> **¿"Cualquier persona" no es inseguro?** El backend llama al script desde el servidor, sin iniciar sesión en Google, así que la Web App tiene que aceptar peticiones anónimas. Lo que la protege es el **secreto compartido**: sin él, el script responde "No autorizado" y no hace nada.

**Comprobar:** pega esa URL en el navegador. Debe mostrar:
```json
{"ok":true,"servicio":"ManualIA","mensaje":"La Web App está activa. Usa POST."}
```

## Parte F — Conectar el backend

22. Abre tu `.env` y pega la URL en la línea `APPS_SCRIPT_URL=` (sin espacios ni comillas):
    ```
    APPS_SCRIPT_URL=https://script.google.com/macros/s/AKfy.../exec
    ```
    `APPS_SCRIPT_SECRETO` ya está lleno (es el mismo valor que pegaste en la Parte C).
23. Reinicia la API:
    ```powershell
    docker compose up -d
    ```

## Parte G — Probar

24. En http://localhost:4200, entra como **admin**, abre un manual y pulsa **Publicar**.
25. Deberías ver:
    - el aviso "Publicado…" y el botón **"Abrir en Google Docs"**;
    - el Doc en tu Drive, dentro de **"Manuales – Valle Verde"**;
    - un correo **"Nuevo manual publicado: …"** en los destinatarios.
26. Si pulsas **"Volver a publicar"**, se **actualiza el mismo Doc** (no se crea otro) y el correo dice "Manual actualizado".

---

## Si cambias el código del script

Cada **"Nueva implementación"** genera una URL distinta. Para conservar la misma URL:
**Implementar → Gestionar implementaciones → ✏️ (editar) → Versión: "Nueva versión" → Implementar.**

## Problemas comunes

| Mensaje en ManualIA | Causa probable | Solución |
|---|---|---|
| `faltan APPS_SCRIPT_URL y APPS_SCRIPT_SECRETO` | El `.env` no tiene la URL | Parte F y reiniciar la API |
| `No autorizado` | El secreto no coincide | Copiar de nuevo el valor exacto del `.env` a la propiedad `SECRETO` |
| `Apps Script no devolvió JSON` | La Web App no tiene acceso "Cualquier persona" | Gestionar implementaciones → cambiar el acceso |
| `Falta la propiedad DESTINATARIOS` | No se creó la propiedad | Parte C |
| `Apps Script tardó demasiado` | Google lento | Reintentar; revisar **Ejecuciones** en el editor de Apps Script |

Los errores del lado de Google se ven en el editor de Apps Script → **"Ejecuciones"** (ícono de lista en la barra izquierda).

**Límite:** una cuenta personal de Gmail puede enviar unos 100 correos al día desde Apps Script.
