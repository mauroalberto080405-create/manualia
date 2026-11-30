# ManualIA · Frontend

Angular 22 (standalone components, signals, sin zone.js). La documentación completa está en el [README principal](../README.md).

```bash
npm install
npm start                      # http://localhost:4200 (ng serve --poll 2000, necesario en carpetas de OneDrive)
npx ng test --watch=false      # tests con Vitest
npx ng build                   # build de producción
```

La API debe estar corriendo en `http://localhost:8000` (`docker compose up` en la raíz del proyecto).

| Carpeta | Contenido |
|---|---|
| `src/app/core/` | Servicios (auth, manuales, conocimiento, toasts, tema), interceptor de auth, guards y modelos |
| `src/app/paginas/` | Pantallas: auth, manuales (lista, nuevo, detalle, editor) y preguntar |
| `src/app/compartido/` | Componentes reutilizables: Turnstile, toasts, botón de tema, reglas de contraseña |
| `src/styles.css` | Estilos globales con variables de tema (claro/oscuro) |
