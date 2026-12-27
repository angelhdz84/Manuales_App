# Fuentes y créditos

## Créditos obligatorios de diseño

- **unslop** — creado por Damir Sokolovsky ([@heydamir](https://x.com/heydamir), https://heydamir.design/unslop), bajo licencia **CC BY 4.0**. Se usaron sus principios anti-slop (un solo elemento protagonista, quitar brillos y gradientes decorativos, etiquetas sin emoji, espaciado deliberado) en `base.css`, `video.html` y las guías de revisión. Este crédito debe conservarse en copias o adaptaciones de esas guías.
- **frontend-design** (anthropics): criterios de dirección visual y jerarquía.
- **rams** (rams-design): criterios de accesibilidad y minimalismo.
- **choreograph**, **animate**, **review-animations** (emilkowalski): criterios de coreografía, easing y revisión de movimiento.

Repositorio local de referencia: `F:\REPOSITORIOS GitHUB\Desing_System\skills\`.

## Skills y recursos de terceros

| Recurso | Licencia | Dónde se usa |
| --- | --- | --- |
| `jsQR` 1.4.0 | Apache License 2.0 | `scripts/_vendor/qr/jsQR.js`; licencia en `scripts/_vendor/qr/jsQR.LICENSE.txt`. |
| `pngjs` 7.0.0 | MIT | `scripts/_vendor/qr/pngjs/`; licencia en `scripts/_vendor/qr/pngjs.LICENSE.txt`. |
| `qrcode` (Python) | BSD | Dependencia pip para generar `qr-apk.png`. |
| `PyPNG` | MIT | Dependencia pip para escribir PNG sin Pillow. |
| `PyYAML` | MIT | Dependencia pip declarada para datos y configuración. |
| `colorama` | BSD | Dependencia pip declarada para salida de consola. |
| `Playwright` | Apache License 2.0 | Captura de pantallas, grabación del video y QA en navegador. |
| `Pillow` | MIT-CMU | Dependencia pip opcional (análisis de imágenes). |
| `ffmpeg` / `ffprobe` | LGPL/GPL según la compilación instalada | Codificación H.264, póster y verificación con `ffprobe`. El usuario debe usar una compilación acorde a su caso de uso. |

## Notas

- Los paquetes npm de `jsQR` y `pngjs` se descargaron una vez para vendorizarlos en `scripts/_vendor/qr/`; la skill no requiere `npm install` al ejecutarse.
- Las plantillas HTML, CSS y los scripts de `manual-app-comercial` son propios de esta skill.
- Si redistribuyes la skill, conserva los archivos de licencia de `scripts/_vendor/qr/` y este documento.
