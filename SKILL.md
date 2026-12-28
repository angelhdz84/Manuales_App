---
name: manual-app-comercial
description: Convierte el repositorio de una app en un paquete comercial offline listo para vender. Genera ficha-cliente.html y kit-comercial.html (HTML monolítico sin JS ni recursos externos), QR que apunta directo al APK en HTTPS, video en 9:16, 16:9 y/o 1:1 (30 fps, H.264, 22 s por defecto, sin audio salvo --audio con licencia), póster, capturas reales y una carpeta validacion/ con evidencia. Usar cuando el usuario pida un manual comercial, ficha de cliente, kit de ventas, brochure, dossier, demo o video promocional a partir de una app o su repo; también cuando pida QR de descarga de APK o material de venta para una app Android.
---

# Manual comercial de app

Convierte un repo de app en material de venta verificable. El repo se lee en solo lectura. Nada se inventa: lo que no existe se muestra como "Pendiente de confirmar".

## Entregables

| Archivo | Qué es |
| --- | --- |
| `ficha-cliente.html` | Documento para el cliente: propuesta, funciones con capturas, cómo funciona, precio, QR/descarga y contacto. |
| `kit-comercial.html` | Documento interno: posicionamiento, público, beneficios, guion de demo, objeciones, textos listos, FAQ y verificación del APK. |
| `qr-apk.png` | QR que apunta exactamente a la URL HTTPS del APK. Validado con descarga real, `Content-Type`, tamaño, manifiesto y SHA-256. |
| `video-9x16.mp4`, `video-16x9.mp4`, `video-1x1.mp4` | Videos de ~22 s (ajustable con `--duracion`), 30 fps, H.264/yuv420p, timbre distinto por formato. Solo los formatos pedidos. |
| `poster.jpg` y `poster-<formato>.jpg` | Miniatura del video (fotograma estable de la segunda captura al 47 % de la duración, con caption visible). `poster.jpg` copia el del primer formato. |
| `capturas/` | Capturas reales de la app, en PNG. |
| `datos.json` | Fuente única de verdad: identidad, comercial, capturas, APK, PC opcional, contacto (incluye WhatsApp) y marca. |
| `validacion/` | `reporte.md`, `resultado.json`, `qr-apk.json`, `pendientes.json`, `qa/` con capturas a 1440, 768 y 320 px y `video-fuente.html`. |

## Flujo

1. **Entorno.** Ejecuta `python scripts/check_entorno.py`. Si falta algo, instálalo antes de seguir (ver `references/ingesta-repo.md`). Para grabar video hace falta el ffmpeg propio de Playwright: `python -m playwright install ffmpeg`; el ffmpeg del sistema se usa para codificar el MP4 y el póster.
2. **Ingesta del repo (solo lectura).** Recorre el repo y extrae identidad, funciones, versión, capturas, precio, público, contacto y URL del APK. Usa `references/ingesta-repo.md` como checklist. Nunca edites el repo de la app ni copies secretos (`.env`, tokens, keystores, rutas internas) a `datos.json`.
3. **Preguntas mínimas.** Pide solo lo que falte y sea necesario. Si el usuario no responde, deja el campo vacío y se renderizará "Pendiente de confirmar" (y se listará en `validacion/pendientes.json`). No bloquees el trabajo por datos opcionales.
4. **Capturas.** Sirve la app en local y captura con Playwright MCP: `browser_navigate`, `browser_resize`, `browser_snapshot`, `browser_click`, `browser_fill_form`/`browser_type` y `browser_take_screenshot`. Comprueba que cada interacción funciona (pestañas, filtros, formulario). Respaldo reproducible: `scripts/capture_screens.py` con un `plan-capturas.json`. Ver `references/captura-playwright.md`.
5. **QR y APK.** `scripts/make_qr.py` valida la URL HTTPS (200 tras redirecciones, `Content-Type` de APK, tamaño, SHA-256, ZIP con `AndroidManifest.xml`, versión esperada) y genera `qr-apk.png`; luego lo decodifica con `scripts/qr_decode.mjs` y exige coincidencia exacta. Ver `references/qr-apk.md`.
6. **Manuales.** `scripts/make_manual.py` renderiza ambos HTML con `datos.json`, las capturas y el QR incrustados. Agrega el enlace de WhatsApp y, si `pc.url` existe, un bloque de descarga para Windows. Sin JS, sin CDN, sin fuentes externas. Ver `references/diseno-offline.md` y `references/copy-comercial.md`.
7. **Video.** `scripts/make_video.py` inyecta los datos en `assets/plantilla/video.html`, graba con Playwright + Chrome y codifica con ffmpeg. Sin `--audio` el video no lleva sonido. Solo se acepta música o voz con licencia explícita del usuario. Ver `references/video-formatos.md`.
8. **Validación.** `scripts/validate.py` revisa HTML offline (recursos externos, imágenes `data:`, anclas, pie, acentos), QR contra la URL, videos con `ffprobe` y QA en navegador a 1440, 768 y 320 px con contraste y desbordamiento. Corrige todo fallo antes de entregar. Ver `references/validacion.md`.
9. **Cierre.** Resume al usuario qué se validó, qué quedó pendiente de confirmar y qué archivo abrir. Si vas a publicar la skill, sigue `references/validacion.md` (evals y empaquetado).

## Comandos

Sustituye `APP` por la carpeta de trabajo de la app (por ejemplo `demo/`).

```bash
python scripts/check_entorno.py

python scripts/make_qr.py --datos APP/datos.json --datos-salida APP/datos.json \
  --qr APP/qr-apk.png --reporte APP/validacion/qr-apk.json

python scripts/make_manual.py --datos APP/datos.json --capturas APP/capturas \
  --qr APP/qr-apk.png --salida APP --strict

python scripts/make_video.py --datos APP/datos.json --capturas APP/capturas \
  --qr APP/qr-apk.png --salida APP --formatos all --duracion 22

python scripts/validate.py --datos APP/datos.json --salida APP --formatos all \
  --ffprobe "ruta/a/ffprobe" --chrome "ruta/a/chrome"
```

- `make_manual.py` sin `--strict` devuelve código 0 aunque falten campos y lista los pendientes; con `--strict` falla si falta un requerido.
- `make_video.py --solo-fuente` genera `validacion/video-fuente.html` con `?t=4.5` para inspeccionar un fotograma congelado sin grabar.
- `--formatos` acepta `all` o una lista: `9:16`, `16:9`, `1:1`. El audio es opcional (`--audio archivo.mp3`) y solo con licencia.
- `validate.py --sin-navegador` omite el QA visual; `--exigir-navegador` convierte la omisión en fallo.

## Reglas que no se negocian

- **No inventar.** Ni cifras, ni testimonios, ni clientes, ni funciones que el repo no respalde. Lo ausente se rotula "Pendiente de confirmar".
- **Repo en solo lectura.** No modifiques archivos de la app para "mejorar" el material. Las capturas se toman de la app tal como está.
- **Sin secretos.** Revisa `datos.json`, HTML y reportes antes de entregar: fuera correos internos, tokens, rutas `C:\Users\...`, `file:///`, IPs privadas y claves.
- **QR = APK directo.** El QR contiene la URL HTTPS del APK, no una página intermedia ni una tienda. Android únicamente; si la app es iOS, el QR no aplica y se dice explícitamente.
- **Offline real.** Los HTML abren con `file://` y sin red. Cero `<script>`, cero `<link rel="stylesheet">`, cero `http(s)` en `src`/`href` de recursos. Las imágenes son `data:` URI.
- **Accesibilidad.** `lang="es"`, un solo `h1`, skip link, `main#contenido`, foco visible, contraste ≥ 4.5:1 en texto, `alt` en cada imagen, sin desbordamiento horizontal a 320 px.
- **Video sobrio.** Movimiento con propósito, sin parpadeos ni zooms agresivos; sin audio salvo licencia. Respeta la marca y el acento de la app.
- **Datos de demo.** Si usas un APK de ejemplo que no es de la app, dilo en `apk.nota` y en la entrega.

## Referencias

- `AGENTS.md`: reglas de mantenimiento, flujo de sincronización y trampas conocidas.
- `SPEC.md`: especificación funcional, línea de tiempo del video y criterios de aceptación.
- `references/ingesta-repo.md`: qué leer del repo, schema de `datos.json`, entorno y permisos.
- `references/copy-comercial.md`: posicionamiento, beneficios, objeciones y textos; uso de la skill `positioning`.
- `references/diseno-offline.md`: sistema visual, tokens, componentes, accesibilidad e impresión.
- `references/captura-playwright.md`: flujo con Playwright MCP, plan de respaldo y verificación funcional.
- `references/video-formatos.md`: línea de tiempo de 22 s, formatos, ffmpeg, póster y audio con licencia.
- `references/qr-apk.md`: validación del APK y del QR, errores frecuentes.
- `references/validacion.md`: qué comprueba `validate.py`, evals con `skill-creator` y empaquetado.
- `references/skills-recomendadas.md`: skills de diseño y posicionamiento usadas como referencia.
- `references/fuentes-creditos.md`: créditos obligatorios (incluido `heydamir/unslop`, CC BY 4.0).

## Plantillas y activos

- `assets/plantilla/base.css`: hoja de estilos completa que `make_manual.py` incrusta en ambos HTML.
- `assets/plantilla/video.html`: escena animada de 22 s con variantes 9:16, 16:9 y 1:1 controladas por `?formato=` y `?duracion=`.
- `assets/plantilla/datos.ejemplo.json`: `datos.json` mínimo comentado con todos los campos.
- `scripts/_vendor/qr/`: `jsQR` y `pngjs` embebidos (con licencias) para decodificar el QR sin dependencias externas.
