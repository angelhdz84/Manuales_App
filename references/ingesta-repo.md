# Ingesta del repositorio y datos

## Regla base

Lee el repo de la app en modo solo lectura. No ejecutes migraciones, no instales dependencias dentro del repo de la app, no edites archivos ni hagas commits ahí. Lo único que se escribe va en la carpeta de trabajo (`APP/`), por ejemplo `demo/`.

## Dónde mirar

| Fuente | Qué extraer |
| --- | --- |
| `package.json`, `app.json`, `pubspec.yaml`, `build.gradle`, `Cargo.toml`, `pyproject.toml` | Nombre, versión, descripción, scripts de arranque. |
| `README.md` | Propósito, público, funciones, cómo se ejecuta. |
| `docs/`, `wiki/`, `*.md` | Negocio, precios, posicionamiento, contacto, FAQ, objeciones, guion de demo. |
| `CHANGELOG.md` | Versión vigente y funciones recientes (respaldo de "novedades"). |
| `fastlane/metadata/android/*` | Título, descripción corta y larga, capturas de tienda. |
| `assets/`, `public/`, `static/`, `resources/` | Logo, icono, imágenes de producto, capturas existentes. |
| `.env.example` (solo nombres de variables), `docs/` | URL pública de descarga. Nunca leas `.env` real ni keystores. |
| Código de la app | Rutas, pantallas, acciones y textos visibles para el guion de demo. |

Si el repo no tiene información de negocio, revisa si el usuario la pasó en la conversación. No busques en la web datos de la app salvo que el usuario lo pida y la fuente sea oficial.

## Qué nunca entra en `datos.json`

- Tokens, contraseñas, claves API, `service_account.json`, keystores, `.jks`, `.env` reales.
- Correos internos, teléfonos personales o datos de clientes reales.
- Rutas absolutas de la máquina (`C:\Users\...`), `file:///`, nombres de usuario del sistema.
- Capturas con datos sensibles sin anonimizar (clientes reales, DNI, cuentas bancarias).

Si aparece un dato sensible, omítelo y anota en la entrega que se excluyó por privacidad.

## Entorno

`python scripts/check_entorno.py` comprueba Python, Node, Chrome/Edge, ffmpeg/ffprobe y los paquetes necesarios. Instalación típica:

```bash
python -m pip install pyyaml qrcode pypng colorama playwright pillow
python -m playwright --version
```

- Si `playwright install` (navegadores) es lento o no hay red, no hace falta: Playwright puede lanzar Chrome o Edge del sistema con `executable_path`/`--chrome` (los scripts ya buscan Chrome y Edge en rutas estándar y en `CHROME_PATH`).
- Para **grabar video** sí hace falta el binario ffmpeg propio de Playwright: `python -m playwright install ffmpeg` (descarga ~1,6 MB en `ms-playwright/ffmpeg-*`). El `ffmpeg` del sistema se usa para codificar el MP4 y crear el póster, no para grabar. Si la descarga falla, baja `ffmpeg-win64.zip` de `https://cdn.playwright.dev/dbazure/download/playwright/builds/ffmpeg/1013/ffmpeg-win64.zip` y descomprímelo en `%LOCALAPPDATA%\ms-playwright\ffmpeg-1013\`.
- El decodificador de QR usa `scripts/qr_decode.mjs` con `jsQR` y `pngjs` embebidos en `scripts/_vendor/qr/`. Solo necesita Node 18 o superior. No instales `opencv-python` ni paquetes npm.
- `ffmpeg` y `ffprobe` se buscan en `PATH` o en `FFMPEG_BIN`/`FFPROBE_BIN`. Pasa `--ffmpeg`/`--ffprobe` si están en una ruta no estándar.

## Estructura de trabajo

```text
APP/
  datos.json
  capturas/
    01-hoy.png
    02-visitas.png
    ...
  qr-apk.png
  ficha-cliente.html
  kit-comercial.html
  video-9x16.mp4
  video-16x9.mp4
  video-1x1.mp4
  poster.jpg
  poster-9x16.jpg / poster-16x9.jpg / poster-1x1.jpg
  validacion/
    reporte.md
    resultado.json
    qr-apk.json
    pendientes.json
    qa/
    video-fuente.html
```

`datos.json` puede vivir en `APP/datos.json` y las capturas en `APP/capturas/`. Los scripts asumen esas rutas si no pasas `--capturas` ni `--qr`.

## Schema de `datos.json`

```json
{
  "app": {
    "nombre": "Nombre",
    "tagline": "Frase corta de beneficio",
    "descripcion_corta": "Una línea para el video",
    "descripcion": "Párrafo de 2 a 3 frases",
    "version": "1.19.0",
    "plataforma": "Android",
    "categoria": "Gestión de visitas",
    "color": { "acento": "#0e6b5c", "fondo": "#f5f1e8", "tinta": "#1c1b18" },
    "logo": { "texto": "RC", "imagen": "logo.png" }
  },
  "comercial": {
    "problema": "Dolor concreto, en presente",
    "publico": "A quién le habla, con contexto",
    "propuesta_valor": "Una o dos frases con verbo y resultado",
    "elevator_pitch": "Frase de presentación en 20 palabras",
    "posicionamiento": {
      "para": "", "que_es": "", "que_hace": "", "a_diferencia_de": "", "prueba": ""
    },
    "beneficios": [{ "titulo": "", "texto": "" }],
    "diferenciadores": ["", ""],
    "funciones": [
      { "titulo": "", "texto": "", "captura": "01-pantalla.png", "alt": "", "icono": "route" }
    ],
    "como_funciona": [{ "titulo": "", "texto": "" }],
    "precio": {
      "plan": "", "importe": "", "periodo": "", "nota": "", "incluye": ["", ""]
    },
    "guion_demo": [{ "paso": "", "que_decir": "", "captura": "01-pantalla.png" }],
    "objeciones": [{ "objecion": "", "respuesta": "" }],
    "preguntas_frecuentes": [{ "pregunta": "", "respuesta": "" }],
    "textos": { "whatsapp": "", "email": "", "redes": "" }
  },
  "capturas": [
    { "archivo": "01-pantalla.png", "titulo": "", "texto": "", "alt": "" }
  ],
  "apk": {
    "url": "https://dominio/ruta/app.apk",
    "version": "1.19.0",
    "nota": "Aclaración opcional"
  },
  "pc": {
    "url": "https://dominio/ruta/app.exe",
    "etiqueta": "Windows",
    "descripcion": "Ejecutable portátil para Windows, sin instalación.",
    "version": "1.19.0",
    "tamano": "12,8 MB",
    "content_type": "application/octet-stream",
    "nombre_archivo": "app.exe",
    "sha256": "",
    "validado": "2026-12-28",
    "nota": "Aclaración opcional"
  },
  "contacto": {
    "empresa": "", "persona": "", "cargo": "", "telefono": "", "whatsapp": "", "email": "", "web": ""
  },
  "marca": { "autor": "", "anio": "2026" }
}
```

`make_qr.py` agrega a `apk` los campos validados: `tamano`, `content_type`, `nombre_archivo`, `sha256` y `validado`.

`pc` es opcional. Si trae `url`, `make_manual.py` agrega un botón de descarga y un bloque con versión, tamaño, Content-Type, archivo, SHA-256, fecha de validación y nota. El ejecutable de Windows no se valida en `make_qr.py`; descárgalo aparte, calcula su SHA-256 y guarda la evidencia en `validacion/`.

## Campos requeridos y opcionales

Requeridos (`--strict` falla si faltan): `app.nombre`, `app.tagline`, `app.version`, `app.plataforma`, `comercial.problema`, `comercial.publico`, `comercial.propuesta_valor`, al menos una función en `comercial.funciones`, al menos una captura en `capturas`, `apk.url`, `contacto.empresa` y al menos un medio de contacto (`email`, `telefono`, `whatsapp` o `web`), y `qr-apk.png`.

Opcionales (`pc` solo se renderiza si tiene `url`): `pc.*`, `contacto.persona`, `contacto.cargo`, `contacto.email`, `contacto.web`, `contacto.whatsapp`.

Opcionales (se renderiza "Pendiente de confirmar" o se omite con elegancia): beneficios, cómo funciona, guion de demo, objeciones, FAQ, diferenciadores, precio, elevator pitch, posicionamiento, textos listos, `marca.autor`, `pc.*` (si falta `pc.url` se omite el bloque Windows).

## Iconos disponibles

`check`, `calendar`, `wallet`, `users`, `map-pin`, `chart`, `shield`, `clock`, `file`, `bell`, `download`, `qr`, `phone`, `mail`, `globe`, `arrow`, `message`, `target`, `list`, `layers`, `camera`, `route`. Si el icono no existe, se usa `check`.

## Si el repo es una app móvil y no hay build ejecutable

- Usa capturas existentes del repo (`assets/`, `fastlane/`, `docs/`) si son de la versión vigente y no tienen datos sensibles.
- Si no hay forma de ejecutarla, pide al usuario capturas reales. No sustituyas la app por un mockup sin avisar; si se hace una demo web para capturas, decláralo en `apk.nota` y en la entrega.
