# AGENTS.md - manual-app-comercial

Reglas de trabajo para agentes que mantengan o usen esta skill de OpenCode.

**Idioma**: preguntar y responder siempre en español. El código, los nombres de archivo y los comandos se mantienen verbatim.

## Contexto

Skill que convierte el repositorio de una app (normalmente Android/Windows) en un paquete comercial verificable: ficha para clientes, kit de ventas interno, QR directo al APK, video promocional y evidencia de validación.

- Copia global instalada: `C:\Users\Angel_Code\.config\opencode\skills\manual-app-comercial`
- Repo espejo: `F:\REPOSITORIOS GitHUB\Manuales_App\manual-app-comercial` (rama `master`, remoto `origin` → `https://github.com/angelhdz84/Manuales_App.git`)
- No es una app: no hay build ni `package.json`. Son scripts Python standalone, plantillas HTML y scripts Node puntuales (`scripts/qr_decode.mjs`).
- La carpeta de trabajo de una app concreta (por ejemplo `F:\REPOSITORIOS GitHUB\Manuales_App\aha-citas\`) es el destino de los entregables. El repo fuente de la app se lee en solo lectura.

## Reglas no negociables

- **No inventar datos.** Lo que no exista en el repo o en la respuesta del usuario queda como "Pendiente de confirmar" y se registra en `validacion/pendientes.json`.
- **Repo de la app en solo lectura.** No se modifica para "mejorar" el material. No leer ni copiar `_release/`, `.env`, tokens, keystores ni rutas internas.
- **HTML offline real.** `ficha-cliente.html` y `kit-comercial.html` no llevan `<script>`, ni `<link rel="stylesheet">`, ni recursos `http(s)`, ni `@import`. Las imágenes y el QR van como `data:` URI. Deben abrir con `file://` sin red.
- **Accesibilidad.** `lang="es"`, un solo `h1`, skip link, `main#contenido`, foco visible, contraste ≥ 4.5:1, `alt` en cada imagen, sin desbordamiento horizontal a 320 px. Revisar capturas de `validacion/qa/` a 1440 y 320 px.
- **QR = APK directo.** El QR contiene exactamente la URL HTTPS del APK. Validar descarga real (200 tras redirecciones), `Content-Type`, tamaño, manifiesto Android, versión y SHA-256; luego decodificar el PNG y exigir coincidencia exacta. Si la app no es Android, el QR no aplica y se dice.
- **Video.** Por defecto 30 fps, H.264 (`libx264`), `yuv420p`, `+faststart`, 22 s (rango de validación 21.5–22.5 s, ajustable con `--duracion`). Tres tarjetas de función con ~4.1 s de lectura estable a 22 s y cierre con QR legible > 3 s. Póster en el 47 % de la duración (segunda captura). Variantes `9:16`, `16:9`, `1:1`; solo generar las pedidas.
- **Audio opcional.** Sin `--audio` el video no tiene sonido. Solo se agrega música o voz con licencia confirmada por el usuario. Con `--audio`, el script repite la pista si es corta, aplica fundido de entrada 0,8 s, salida 1,6 s, normaliza a -18 LUFS / techo -1,5 dBTP y codifica AAC 128 kbps, 44.1 kHz, estéreo.
- **Licencia de música.** Pixabay Content License permite uso comercial, modificación y no exige atribución, pero prohíbe vender o redistribuir la pista aislada. Guardar la ficha (`validacion/musica.json`: título, autor, URL, licencia, SHA-256) y no entregar el MP3 suelto. Epidemic Sound exige suscripción activa; no usarlo sin licencia del usuario.
- **Sin secretos ni rutas locales.** Revisar `datos.json`, HTML, reportes y plantillas antes de entregar.

## Flujo de trabajo

1. **Entorno**: `python scripts/check_entorno.py`. Para video, Playwright necesita su propio binario `ffmpeg` (`python -m playwright install ffmpeg`); el ffmpeg del sistema se usa para codificar MP4 y póster.
2. **Ingesta**: leer el repo de la app en solo lectura y completar `datos.json` según `references/ingesta-repo.md`. Preguntar solo lo que falte; no bloquear por datos opcionales.
3. **QR y APK**: `scripts/make_qr.py` y `scripts/qr_decode.mjs`.
4. **Manuales**: `scripts/make_manual.py --strict` renderiza ambos HTML con datos, capturas y QR incrustados.
5. **Video**: `scripts/make_video.py` inyecta `window.__VIDEO_DATA__` en `assets/plantilla/video.html`, graba con Playwright + Chrome y codifica con ffmpeg. Con `--solo-fuente` genera `validacion/video-fuente.html` para inspeccionar fotogramas con `?t=segundos`.
6. **Validación**: `scripts/validate.py` hasta 0 fallos. Revisar `validacion/reporte.md` y `validacion/resultado.json`.
7. **Cierre**: sincronizar cambios entre copia global y repo, pasar `quick_validate.py`, actualizar `files_list.txt`, empaquetar `manual-app-comercial.skill`, commit convencional y push a `master`. Si se actualiza una app concreta, regenerar sus entregables y su validación.

## Comandos de referencia

```bash
python scripts/check_entorno.py
python scripts/make_qr.py --datos APP/datos.json --datos-salida APP/datos.json --qr APP/qr-apk.png --reporte APP/validacion/qr-apk.json
python scripts/make_manual.py --datos APP/datos.json --capturas APP/capturas --qr APP/qr-apk.png --salida APP --strict
python scripts/make_video.py --datos APP/datos.json --salida APP --formatos 16:9 --duracion 22 --audio APP/musica.mp3 --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe"
python scripts/validate.py --salida APP --datos APP/datos.json --formatos 16:9 --ffprobe "ruta/a/ffprobe.exe" --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe" --exigir-navegador
python "C:/Users/Angel_Code/.config/opencode/skills/skill-creator/scripts/quick_validate.py" "ruta/a/manual-app-comercial"
python "C:/Users/Angel_Code/.config/opencode/skills/skill-creator/scripts/package_skill.py" "ruta/a/manual-app-comercial" "ruta/destino"
```

En Windows PowerShell 5.1 no usar `&&` ni `||`; separar con `;`. Python global: `$env:LOCALAPPDATA\Programs\Python\Python314\python.exe` con `-X utf8`. Al escribir archivos usar UTF-8 explícito (`Set-Content -Encoding UTF8` sin `-Encoding UTF8` corrompe acentos).

## Verificación antes de dar por terminado

- `scripts/validate.py` termina con `"ok": true` (0 fallidos, 0 omitidos con `--exigir-navegador`).
- El MP4 tiene resolución, códec, fps, pix_fmt, duración y audio AAC esperados; revisar fotogramas de las tres tarjetas y del cierre.
- El póster muestra una captura con su caption, no una transición a medias.
- `quick_validate.py` responde `Skill is valid!`.
- Copia global y repo coinciden en los archivos de la skill (hash SHA-256).
- `files_list.txt` incluye todos los archivos del repo con rutas relativas.
- `manual-app-comercial.skill` no incluye `.git`, `__pycache__` ni `evals`; verificar sus entradas con `zipfile` antes de publicar.
- Commit hecho y `git push origin master` exitoso; `git status` limpio.

## Trampas conocidas

- Playwright MCP bloquea `file://`; para QA visual usar `validate.py` (Playwright Python) o servir por HTTP local.
- El `.webm` de Playwright empieza cuando la página pinta y la animación arranca en ese instante; trae ~1.5 s de cola estable al final. No recortar pre-roll al inicio: `make_video.py` codifica desde el inicio y recorta con `-t duracion`.
- `?t=segundos` congela todas las animaciones en ese instante para revisar sin grabar.
- La página de pista de Pixabay bloquea `urllib` (403); la URL de descarga del MP3 puede estar en el JSON de la página o en el buscador. Verificar siempre licencia y guardar SHA-256.
- Pistas de la skill: `references/video-formatos.md`, `references/validacion.md`, `SPEC.md`.
