# Capturas con Playwright

## Flujo principal: Playwright MCP

1. **Sirve la app en local.** Por ejemplo, para una app estática:
   `python -m http.server 5173 --bind 127.0.0.1 --directory APP/ruta/app`
   Comprueba que responde antes de abrir el navegador.
2. **Abre y fija viewport móvil.**
   - `browser_navigate` a `http://127.0.0.1:5173/`.
   - `browser_resize` a `390 x 844` (móvil estándar) o `430 x 932` si la app lo pide.
3. **Explora con `browser_snapshot`.** Localiza pestañas, filtros, formularios y estados. No adivines selectores: el snapshot trae las referencias y roles.
4. **Prueba cada interacción de verdad.** Haz clic en la pestaña, escribe en el buscador, envía el formulario. Verifica con `browser_snapshot` que el resultado cambia (por ejemplo, que el total sube o que la lista se filtra). Esto es la prueba funcional de la app.
5. **Captura con `browser_take_screenshot`.** Guarda en `APP/capturas/` con nombres ordenados: `01-hoy.png`, `02-visitas.png`, etc. Usa `fullPage: false` para pantalla móvil y `scale: "device"` si el navegador lo permite. Vuelve al estado limpio antes de la captura final (borra el texto de prueba).
6. **Revisa cada captura.** Ábrela con la herramienta de lectura de imágenes. Verifica que no haya datos de prueba, scroll raro, texto cortado ni estados de error. Corrige y repite.
7. **Cierra** con `browser_close` y detén el servidor local al terminar.

Nombres de herramientas MCP usados: `browser_navigate`, `browser_resize`, `browser_snapshot`, `browser_click`, `browser_fill_form`, `browser_type`, `browser_take_screenshot`. Si MCP no está disponible, usa el respaldo.

## Respaldo reproducible: `scripts/capture_screens.py`

```bash
python scripts/capture_screens.py --plan plan-capturas.json --salida APP/capturas --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe"
```

Plan de ejemplo (`plan-capturas.json`):

```json
{
  "base_url": "http://127.0.0.1:5173",
  "viewport": { "width": 390, "height": 844 },
  "device_scale_factor": 2,
  "is_mobile": true,
  "has_touch": true,
  "espera_ms": 300,
  "locale": "es-ES",
  "pasos": [
    { "accion": "goto", "ruta": "/", "esperar": "#app" },
    { "accion": "screenshot", "archivo": "01-hoy.png" },
    { "accion": "click", "selector": "[data-tab=visitas]" },
    { "accion": "screenshot", "archivo": "02-visitas.png" },
    { "accion": "click", "selector": "[data-tab=cobros]" },
    { "accion": "screenshot", "archivo": "03-cobros.png" },
    { "accion": "click", "selector": "[data-tab=clientes]" },
    { "accion": "fill", "selector": "#buscar-cliente", "texto": "Aurora" },
    { "accion": "wait_for", "selector": "#lista-clientes .cliente:not(.oculto)" },
    { "accion": "fill", "selector": "#buscar-cliente", "texto": "" },
    { "accion": "click", "selector": "[data-tab=clientes]" },
    { "accion": "screenshot", "archivo": "04-clientes.png" }
  ]
}
```

Acciones soportadas: `goto` (con `ruta`, `esperar`, `wait_until`), `click` (`selector`), `fill` (`selector`, `texto`), `press` (`selector`, `tecla`), `wait` (`ms`), `wait_for` (`selector`, `estado`), `scroll` (`y`), `screenshot` (`archivo`, `full_page`, `espera_ms`). Devuelve JSON con capturas creadas y errores de consola.

El respaldo usa `device_scale_factor: 2`, así que produce PNG de 780 x 1688 para video y manuales más nítidos. Si el navegador MCP guarda a 1x, ejecuta el respaldo para la versión final de las capturas.

## Qué capturar

- Una captura por función clave, en el mismo orden que `comercial.funciones` y `comercial.guion_demo`.
- La primera captura es la del hero de la ficha: elige la pantalla más representativa.
- Para video se usan hasta tres capturas con captura asociada en `funciones`; si faltan, se completan desde `capturas`.
- Evita capturas con teclado abierto, diálogos del sistema, errores de consola o datos personales.

## Verificación funcional mínima

Antes de dar la app por probada, comprueba al menos una interacción por pestaña principal y que un formulario actualiza su resultado. Anota en la entrega qué se probó (por ejemplo: "pestañas Hoy/Visitas/Cobros/Clientes, filtro de visitas, búsqueda de clientes y registro de cobro con actualización del total").

## Errores frecuentes

- `favicon.ico` 404 en consola: añade un favicon `data:` a la app o ignóralo si no afecta la captura.
- El servidor no está corriendo: `browser_navigate` falla con `ERR_CONNECTION_REFUSED`.
- El navegador MCP no tiene Chromium: los scripts de respaldo lanzan Chrome o Edge del sistema.
- Capturas a 1x en video: se ven suaves al escalar a 1080 px; usa el respaldo con `device_scale_factor: 2`.
