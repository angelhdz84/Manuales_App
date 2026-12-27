# Video comercial en tres formatos

## Formatos

| Formato | Archivo | Resolución | Póster | Uso típico |
| --- | --- | --- | --- | --- |
| `9:16` | `video-9x16.mp4` | 1080 x 1920 | `poster-9x16.jpg` | Reels, TikTok, Shorts, estados de WhatsApp |
| `16:9` | `video-16x9.mp4` | 1920 x 1080 | `poster-16x9.jpg` | Web, presentaciones, YouTube |
| `1:1` | `video-1x1.mp4` | 1080 x 1080 | `poster-1x1.jpg` | Feed de Instagram, LinkedIn, fichas de producto |

Especificación común: 30 fps, H.264 (`libx264`), `yuv420p`, `+faststart`, 12 s por defecto (rango válido en validación: 11.5–12.5 s), sin pista de audio salvo `--audio`. `poster.jpg` es copia del póster del primer formato grabado.

## Línea de tiempo (12 s)

| Tramo | Qué se ve |
| --- | --- |
| 0.0–2.7 s | Entrada de marca: kicker con nombre, versión y plataforma; tagline; descripción corta. El dispositivo aparece desde abajo. |
| 2.7–5.0 s | Captura 1 con tarjeta de caption "01". |
| 5.0–6.9 s | Captura 2 con caption "02". |
| 6.9–8.9 s | Captura 3 con caption "03". El dispositivo se retira a los ~8.9 s. |
| 9.2–12.0 s | Cierre: "Escanea y descarga", nombre, tagline, URL del APK sin protocolo y tarjeta con el QR. |

Los tiempos son porcentajes de `--dur` dentro de `assets/plantilla/video.html` (`@keyframes`). El fundido de cada elemento usa `cubic-bezier(0.16, 1, 0.3, 1)`, sin rebotes ni giros. Cada caption dura al menos ~1.4 s en pantalla.

## Cómo se graba

1. `make_video.py` arma `validacion/video-fuente.html`: la plantilla con `window.__VIDEO_DATA__` incrustado (colores de marca, textos, hasta 3 capturas en `data:` URI y QR en `data:` URI).
2. Playwright abre Chrome, fija viewport y `record_video_size` al tamaño exacto del formato, carga `video-fuente.html?formato=9x16&duracion=12`, espera `window.__ready === true` y deja correr la animación `duracion + 0.4 s`.
3. Cierra el contexto y localiza el `.webm` generado por Playwright. Playwright exige su propio binario `ffmpeg` (instálalo una vez con `python -m playwright install ffmpeg`; no sirve el ffmpeg del sistema para grabar).
4. Calcula el pre-roll con la duración real del `.webm` (`duracion - (duracion + 1.4)` como inicio; el webm de Playwright suele declarar ~0.9 s de más) y re-codifica con ffmpeg: `-ss inicio`, `scale` + `pad` (si hace falta) + `fps=30` + `format=yuv420p`, `libx264 -preset medium -crf 20 -movflags +faststart`, `-t duracion`, `-an` si no hay audio.
5. Genera el póster con `-ss 4.6` (fotograma estable de la segunda captura, con su caption visible) y `-q:v 2`.

Opciones útiles:

```bash
# Solo el HTML fuente para inspeccionar fotogramas congelados
python scripts/make_video.py --datos APP/datos.json --salida APP --solo-fuente
# Abrir validacion/video-fuente.html?formato=16x9&t=4.2 en Chrome para ver ese instante
# Un solo formato
python scripts/make_video.py --datos APP/datos.json --salida APP --formatos 9:16
# Resolución de codificación y ejecutable
python scripts/make_video.py ... --crf 18 --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe" --ffmpeg "ruta/ffmpeg.exe"
```

`--formato` acepta `9:16`, `16:9`, `1:1` o `all`. El parámetro `?t=` congela todas las animaciones en ese segundo (`animation-delay: -t`), útil para revisar sin grabar.

## Audio

- Por defecto el video no lleva sonido. No añadas música, voces ni efectos generados sin permiso.
- Solo con `--audio archivo.mp3|wav|m4a` y licencia confirmada por el usuario (música propia, con licencia comercial o voz autorizada). El script recorta/rellena con `apad`, codifica AAC 128 kbps, 44.1 kHz, estéreo.
- Anota en la entrega la pista usada y su licencia.

## Proveedor de ffmpeg

El script busca `--ffmpeg`, `FFMPEG_BIN`, `ffmpeg` en `PATH`, y rutas comunes de Windows. `ffprobe` se busca igual (`--ffprobe`, `FFPROBE_BIN`, `PATH`) en `validate.py`. No hardcodees rutas de tu máquina en la skill ni en los datos.

## Buenas prácticas de motion

- Un solo foco por momento: primero marca, luego capturas, luego cierre con QR.
- No más de 3 capturas; si la app tiene más, elige las que cuentan la historia del guion.
- El QR final debe quedar legible al menos 2.5 s y con buen contraste (tarjeta blanca sobre el fondo).
- Mantén el texto de caption en 1–2 líneas; a 9:16 el caption admite ~60 caracteres por línea, a 1:1 menos.
- Revisa el póster: debe mostrar una captura con su caption, no una transición a medias.
- Respeta `prefers-reduced-motion` en el HTML de los manuales; el video es una pieza animada aparte.
