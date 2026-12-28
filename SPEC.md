# SPEC - manual-app-comercial

Especificación funcional de la skill de OpenCode que convierte el repositorio de una app en un paquete comercial offline y verificable.

## 1. Propósito

Producir material de venta real para una app (ficha de cliente, kit comercial interno, QR de descarga, capturas, video promocional y validación) sin inventar datos y sin depender de servicios externos en los HTML entregados.

## 2. Entradas

- Repo de la app en solo lectura: identidad, versión, funciones, capturas reales, precio, público, contacto, URL del APK o EXE.
- Respuestas del usuario para datos que no estén en el repo.
- Capturas PNG reales de la app.
- URL HTTPS directa al APK (o a la release que lo contiene).
- Pista de música opcional con licencia confirmada por el usuario.

Regla de datos: **nunca inventar**. Lo ausente se rotula "Pendiente de confirmar" y se lista en `validacion/pendientes.json`.

## 3. Salidas

Carpeta de trabajo de la app (`APP/`):

| Archivo | Contenido |
| --- | --- |
| `ficha-cliente.html` | Documento para el cliente: propuesta, funciones con capturas, cómo funciona, precio, QR/descarga, contacto. |
| `kit-comercial.html` | Documento interno: posicionamiento, público, beneficios, guion de demo, objeciones, textos, FAQ y verificación del APK. |
| `datos.json` | Fuente única de verdad: identidad, comercial, capturas, APK, PC opcional, contacto y marca. |
| `qr-apk.png` | QR que decodifica exactamente a la URL HTTPS del APK. |
| `capturas/` | Capturas reales en PNG. |
| `video-9x16.mp4`, `video-16x9.mp4`, `video-1x1.mp4` | Videos de 22 s por defecto, 30 fps, H.264/yuv420p. Solo formatos pedidos. |
| `poster.jpg`, `poster-<formato>.jpg` | Miniatura del video; fotograma estable de la segunda captura al 47 % de la duración. |
| `validacion/` | `reporte.md`, `resultado.json`, `qr-apk.json`, `pc-windows.json` (si aplica), `musica.json` (si hay audio), `pendientes.json`, `qa/` y `video-fuente.html`. |

## 4. Requisitos funcionales

### 4.1 HTML offline

- Monolítico: CSS en `<style>`, imágenes y QR en `data:` URI.
- Cero `<script>`, cero recursos externos, cero `http(s)` en `src`/`href` de recursos, sin `@import` ni `url(http...)`.
- `<!DOCTYPE html>`, `lang="es"`, charset UTF-8, viewport, `title`, un solo `<h1>`, skip link a `#contenido`, `<main id="contenido">`.
- Footer con clase `site-footer`, contacto y "Todos los derechos reservados".
- Todas las imágenes con `alt`; el QR con alt que incluya "Código QR".
- `@media print` incluido; contraste de texto ≥ 4.5:1; sin desbordamiento horizontal a 320 px.
- Sin marcadores de plantilla, rutas locales, secretos ni enlaces vacíos.

### 4.2 QR y APK

- `apk.url` en HTTPS; el QR contiene esa URL exacta.
- Validación de descarga real: HTTP 200 tras redirecciones, `Content-Type` de APK, tamaño, ZIP con `AndroidManifest.xml`, versión esperada y SHA-256.
- Decodificación del PNG con `scripts/qr_decode.mjs` y coincidencia exacta.
- Si existe `pc.url`, validar aparte el ejecutable Windows (tamaño, `Content-Type`, SHA-256, cabecera `MZ`) y documentarlo en `validacion/pc-windows.json`.

### 4.3 Video

- Formatos: `9:16` (1080x1920), `16:9` (1920x1080), `1:1` (1080x1080).
- Códec H.264 (`libx264`), 30 fps, `yuv420p`, `+faststart`, duración por defecto 22 s (rango de validación 21.5–22.5 s; configurable con `--duracion`, `--min-dur`, `--max-dur`).
- Plantilla `assets/plantilla/video.html` con animaciones por porcentaje de `--dur`; `?formato=` y `?duracion=` controlan la variante; `?t=` congela un instante.
- Línea de tiempo a 22 s: intro 0–2.6 s; captura 1 con tarjeta 01 estable ~4.1 s; captura 2 con tarjeta 02 estable ~4.1 s; captura 3 con tarjeta 03 estable ~4.1 s; cierre con QR legible > 3 s.
- Hasta 3 capturas, mockup de teléfono vertical en 16:9 y 9:16; póster en el 47 % de la duración.
- Grabación con Playwright + Chrome; codificación desde el inicio del `.webm` y recorte de la cola con `-t duracion`.

### 4.4 Audio opcional

- Sin `--audio` no hay pista de sonido.
- Solo se agrega música o voz con licencia confirmada por el usuario.
- Con `--audio`: repetir pista si es corta (`-stream_loop -1`), fundido de entrada 0,8 s, salida 1,6 s, normalización `loudnorm` a -18 LUFS / techo -1,5 dBTP, AAC 128 kbps, 44.1 kHz, estéreo.
- Pixabay Content License: uso comercial y modificación permitidos, sin atribución obligatoria; no vender ni redistribuir la pista aislada. Guardar ficha en `validacion/musica.json` y no entregar el MP3 suelto.
- Epidemic Sound: solo con suscripción activa del usuario.

### 4.5 Scripts

| Script | Función |
| --- | --- |
| `scripts/check_entorno.py` | Comprueba Python, Playwright, Chrome, ffmpeg/ffprobe y Node. |
| `scripts/capture_screens.py` | Captura reproducible con plan JSON. |
| `scripts/make_qr.py` | Valida APK y genera `qr-apk.png`. |
| `scripts/qr_decode.mjs` | Decodifica el QR con jsQR/pngjs embebidos. |
| `scripts/make_manual.py` | Renderiza `ficha-cliente.html` y `kit-comercial.html`. |
| `scripts/make_video.py` | Graba, codifica video, mezcla audio y genera pósters. |
| `scripts/validate.py` | Valida HTML, QR, videos y QA visual offline. |

## 5. Validación y aceptación

- `validate.py` con `--formatos` pedidos, `--ffprobe`, `--chrome` y `--exigir-navegador` debe devolver `"ok": true`, 0 fallidos y 0 omitidos.
- El reporte debe incluir HTML offline, QR/APK, video(s) con códecs/duración y QA a 1440, 768 y 320 px con contraste ≥ 4.5:1.
- `quick_validate.py` de `skill-creator` debe responder `Skill is valid!`.
- Copia global y repo sincronizados; `files_list.txt` con rutas relativas; paquete `manual-app-comercial.skill` regenerado.
- `git status` limpio y push a `master` exitoso.

## 6. Restricciones legales y de seguridad

- No copiar secretos ni `_release/` del repo de la app.
- No usar música, voces ni efectos sin licencia; documentar pista, autor, URL, licencia y SHA-256.
- No inventar precios, testimonios, clientes ni funciones.
- No alojar el APK ni intermediar el QR en páginas propias: el QR va directo a la URL HTTPS oficial.

## 7. Estructura del repo

- `SKILL.md`: instrucciones operativas para el agente.
- `AGENTS.md`: reglas y convenciones de mantenimiento.
- `SPEC.md`: esta especificación funcional.
- `references/`: guías por tema (ingesta, copy, diseño, video, QR, validación).
- `assets/plantilla/`: `base.css`, `video.html`, `datos.ejemplo.json`.
- `scripts/`: automatización Python y decodificador QR Node.
- `evals/`: casos de evaluación con `skill-creator`.
- `files_list.txt`: inventario de archivos del repo.
