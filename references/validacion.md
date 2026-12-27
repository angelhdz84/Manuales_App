# Validación, evals y empaquetado

## `scripts/validate.py`

```bash
python scripts/validate.py --datos APP/datos.json --salida APP --formatos all \
  --ffprobe "ruta/ffprobe" --chrome "ruta/chrome"
```

Salida: código 0 si no hay fallos, 1 si alguno falla. Escribe `validacion/reporte.md` (tabla legible por humanos) y `validacion/resultado.json` (detalle por ítem).

### Qué comprueba

**Cada HTML (`ficha-cliente.html`, `kit-comercial.html`):**

- Existe, `<!DOCTYPE html>`, `lang="es"`, charset, viewport, `title`.
- Un solo `<h1>`; skip link a `#contenido`; `<main id="contenido">`.
- Pie con clase `site-footer`, bloque "Contacto" y "Todos los derechos reservados".
- Cero recursos externos: `img/script/iframe/video/audio/source/embed/object/track/input` con `src`, `srcset`, `poster` o `data` que empiecen por `http(s)://` o `//`; `<link>` a estilos o externo; `@import`; `url(http...)` en CSS.
- CSS incrustado en `<style>` con `@media print`; cero `<script>`; cero `iframe/object/embed`.
- Todas las imágenes tienen `alt`, son `data:image/` y el QR tiene alt con "Código QR".
- Anclas internas (`href="#..."`) resueltas a un `id` existente.
- Sin marcadores de plantilla (`%%`, `{{`, `}}`, `TODO`, `lorem ipsum`, `undefined`, `[object Object]`, `>None<`).
- Sin rutas locales (`C:\`, `file:///`, `/users/`) ni `mailto:`/`tel:` vacíos.

**QR y APK:**

- `apk.url` en HTTPS; existe `qr-apk.png`.
- `apk.version`, `apk.tamano`, `apk.content_type`, `apk.sha256` y `apk.validado` presentes.
- El QR se decodifica con `node scripts/qr_decode.mjs` y coincide exactamente con `apk.url`. Si falta Node, el ítem queda "Omitido" (no falla, pero no se puede dar por verificado el QR).

**Videos (por formato pedido):**

- Existe el MP4; `ffprobe` legible; resolución exacta (1080x1920, 1920x1080 o 1080x1080); códec `h264`; 30 fps; `yuv420p`; duración entre 11.5 y 12.5 s (configurable con `--min-dur` y `--max-dur`).
- Si hay pista de audio, debe ser `aac`; si no, se registra como "sin pista de audio (por defecto)".
- Existe `poster-<formato>.jpg` y `poster.jpg`.

**QA en navegador (Playwright, offline):**

- Lanza Chrome/Edge del sistema (`--chrome`, `CHROME_PATH` o rutas estándar) o Chromium de Playwright.
- Abre cada HTML con `file://` en contexto `offline=True` a 1440x900, 768x1024 y 320x640.
- Cero peticiones externas y cero errores de consola.
- `scrollWidth - innerWidth <= 1` (sin desbordamiento horizontal).
- Todas las imágenes cargan (`complete && naturalWidth > 0`).
- A 1440 mide contraste de `body`, `.hero .lead`, `.btn-primario`, `.card p`, `.section-head p`, `.shot-caption`, `.qr-copy span`, `.site-footer p`; exige ≥ 4.5:1.
- Guarda capturas de página completa en `validacion/qa/<archivo>-<ancho>.png`.

Opciones: `--sin-navegador` omite el QA visual; `--exigir-navegador` convierte "Playwright no disponible" en fallo; `--formatos 9:16,1:1` valida solo esos videos.

### Después de validar

Abre al menos una captura de `validacion/qa/` a 1440 y 320 px y revisa visualmente jerarquía, cortes y legibilidad. Revisa `validacion/reporte.md` y corrige cualquier fallo antes de entregar. Si un dato quedó pendiente, dilo en la respuesta final y enlaza `validacion/pendientes.json`.

## Evals con `skill-creator`

La skill se crea y evalúa siguiendo `skill-creator`: borrador, casos de prueba, ejecución con y sin la skill, revisión cualitativa y cuantitativa, iteración y empaquetado.

- `evals/evals.json`: prompts realistas con `id`, `prompt`, `expected_output` y `files` (fixture o repo de prueba).
- Fixture: `evals/fixture/` con un repo mínimo de app (o referencia a `demo/ruta-clara-repo`).
- Ejecuta cada prompt en un subagente con acceso a la skill instalada y otro sin ella; guarda resultados en `evals/resultados/` (o workspace de iteración).
- Compara: ¿generó ambos HTML?, ¿son offline?, ¿inventó datos?, ¿el QR es real?, ¿los videos cumplen formato?, ¿respetó pendientes y seguridad?, ¿el copy es específico?
- Recoge feedback del usuario, corrige la skill y repite. Genera el visor con `eval-viewer/generate_review.py` si hay workspace de iteración.

## Empaquetado e instalación global

```bash
# Validar estructura rápida (skill-creator)
python "<ruta-skill-creator>/scripts/quick_validate.py" "ruta/a/manual-app-comercial"
# Empaquetar .skill (zip)
python -m scripts.package_skill "ruta/a/manual-app-comercial" --output "ruta/destino"
```

Si `package_skill.py` se ejecuta desde la carpeta de `skill-creator`, usa `python scripts/package_skill.py <skill-folder> --output <destino>`. El paquete `.skill` es un ZIP con la carpeta de la skill dentro.

Instalación global en OpenCode (Windows): copiar la carpeta a `C:\Users\<usuario>\.config\opencode\skills\manual-app-comercial` (o `~/.config/opencode/skills/...` en Linux/macOS). Para instalación local de skills de apoyo en un proyecto:

```bash
npx skills add vercel-labs/skills@find-skills -g -y
npx skills add <repo>@<skill> -p
```

Verifica al final que la skill global tiene `SKILL.md`, `references/`, `assets/`, `scripts/` y que `check_entorno.py` corre desde esa copia.
