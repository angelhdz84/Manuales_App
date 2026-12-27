# Diseño offline

El sistema visual vive en `assets/plantilla/base.css` y `scripts/make_manual.py` lo incrusta completo en cada HTML. Para cambiar el look de todos los manuales, edita esa hoja y los tokens que inyecta `Manual.estilos()`.

## Tokens

| Token | Origen | Respaldo |
| --- | --- | --- |
| `--acento` | `app.color.acento` | `#0e6b5c` |
| `--acento-texto` | Calculado por luminancia del acento | `#ffffff` o `#141414` |
| `--acento-suave` | Acento mezclado con blanco (88 %) | `#e7f1ee` |
| `--fondo` | `app.color.fondo` | `#f6f4ef` |
| `--tinta` | `app.color.tinta` | `#1c1b18` |
| `--sombra`, `--linea` | Fijos en la hoja | — |

`make_manual.py` valida que los colores sean `#rrggbb`; si no, usa el respaldo. El texto sobre acento se elige para superar 4.5:1.

## Tipografía

- Pila del sistema (`ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, ...`). Sin fuentes externas ni `@font-face`.
- Títulos con `letter-spacing` negativo y `line-height` 1.05–1.15; cuerpo con 1.6.
- Monoespaciada del sistema para etiquetas, cifras y datos técnicos.
- `text-wrap: balance` en títulos, `pretty` donde aplique.

## Componentes

- **Portada (hero):** kicker, `h1`, lead, pills de versión/plataforma/categoría, botones de descarga y ancla, nota de validación; a un lado la captura principal en marco tipo dispositivo y su pie.
- **Secciones numeradas:** `section-head` con número en mono, título y entrada breve. Anclas `#resumen`, `#funciones`, `#como-funciona`, `#precio`, `#descarga` en la ficha; 10 secciones en el kit con índice interno.
- **Tarjetas:** `card`, `statement` (propuesta de valor), `feature` con captura, `benefit`, `step`, `price-card`, `qr-card`, `data-list`, `pending` (aviso de dato faltante), `copy-block`, `obj`, `faq` (`<details>` nativo, sin JS), `demo-step`.
- **Encabezado:** barra con marca, navegación de secciones y etiqueta del documento.
- **Pie obligatorio:** marca + tagline, bloque de contacto (`address`), bloque "Documento" con autor, año y versión, y línea legal con empresa, "Todos los derechos reservados" y "HTML offline. Sin conexión ni recursos externos."

## Reglas técnicas

- HTML monolítico: `<style>` incrustado, CSS sin `@import`, imágenes y QR como `data:image/...;base64`. Cero `<script>` (las FAQ usan `<details>`).
- Sin `<link>`, `<iframe>`, `<object>`, `<embed>`, `src`/`href` externos en recursos. Los enlaces de contacto (`mailto:`, `tel:`) y la URL de descarga del APK sí son URLs reales.
- Iconos SVG inline con `aria-hidden="true"`; iconos decorativos nunca anunciados.
- Imágenes con `alt` tomado de `capturas[].alt` o del título de la función.
- `loading="lazy"` en imágenes bajo el pliegue.

## Accesibilidad

- `<!DOCTYPE html>`, `<html lang="es">`, `charset="utf-8"`, viewport, `title` y `meta description` con la marca.
- Un solo `<h1>` por documento; jerarquía `h2`/`h3` sin saltos.
- Skip link visible al enfocar hacia `#contenido`; `<main id="contenido">`.
- `:focus-visible` con contorno de 3 px; enlaces y botones con área mínima de 44 px.
- Contraste mínimo 4.5:1 en texto normal. `validate.py` mide body, lead, botón primario, tarjetas, entradillas, pie de captura, QR y pie de página.
- Reflow a 320 px sin scroll horizontal (el QA lo mide en 1440, 768 y 320).
- `@media (prefers-reduced-motion: reduce)` desactiva transiciones.
- `@media print` en A4: oculta navegación, evita cortes dentro de tarjetas, imprime colores con `print-color-adjust: exact`.

## Impresión y PDF

El HTML imprime directo desde Chrome/Edge (Ctrl+P, A4). No genera PDF por script; si el usuario lo pide, usa la impresión del navegador.

## Criterios de revisión visual

- Jerarquía clara en 3 segundos: marca, promesa, captura, acción.
- Máximo dos pesos tipográficos por pantalla; el acento se usa para acción y datos clave, no para decorar.
- Espaciado consistente en múltiplos de 8; tarjetas con radio y borde suaves.
- Sin texto que se corte ni se solape en 320 px.
- Sin "slop": ni degradados decorativos, ni emojis, ni sombras apiladas, ni animaciones gratuitas. Ver `references/skills-recomendadas.md`.
