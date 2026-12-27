# Skills recomendadas y referencias de diseño

Estas skills se consultaron para definir el sistema visual, el copy y el motion de `manual-app-comercial`. No son dependencias en tiempo de ejecución de los scripts: la skill es autónoma. Si están instaladas, úsalas como guía de revisión.

## Diseño y anti-slop (`F:\REPOSITORIOS GitHUB\Desing_System`)

| Skill | Ruta | Qué aporta a esta skill |
| --- | --- | --- |
| `unslop` (heydamir) | `skills\heydamir\unslop\SKILL.md` | Un solo elemento protagonista por pantalla, quitar gradientes y brillos decorativos, etiquetas sin emoji, tipografía y espaciado deliberados, crédito CC BY 4.0 obligatorio. |
| `frontend-design` (anthropics) | `skills\anthropics\frontend-design\SKILL.md` | Dirección visual propia del producto, jerarquía tipográfica, tokens de color y consistencia entre secciones. |
| `rams` (rams-design) | `skills\rams-design\rams\SKILL.md` | Revisión de accesibilidad, contraste, foco, jerarquía y limpieza visual; menos es más. |
| `choreograph` (emilkowalski) | `skills\emilkowalski\choreograph\SKILL.md` | Coreografía del video: entrada de marca, cambio de capturas, cierre con QR; un foco a la vez. |
| `animate` (emilkowalski) | `skills\emilkowalski\animate\SKILL.md` | Curvas de easing (`cubic-bezier(0.16, 1, 0.3, 1)`), duraciones, solo `transform` y `opacity`. |
| `review-animations` (emilkowalski) | `skills\emilkowalski\review-animations\SKILL.md` | Revisión de la animación: propósito, tiempos por caption, sin parpadeo, póster en fotograma estable. |

## Producto, copy y pruebas

| Skill | Dónde | Uso |
| --- | --- | --- |
| `positioning` | `.agents\skills\positioning\SKILL.md` (local del proyecto, `refoundai/lenny-skills`) | Marco Para / Es / Hace / A diferencia de / Prueba para el posicionamiento y el pitch. |
| `webapp-testing` | `.agents\skills\webapp-testing\SKILL.md` | Pruebas y capturas con Playwright Python (`scripts/with_server.py`), como respaldo de Playwright MCP. |
| `skill-creator` | `C:\Users\Angel_Code\.config\opencode\skills\skill-creator\SKILL.md` | Proceso de borrador, evals, revisión, iteración y empaquetado `.skill`. |
| `generador-informes-offline` | `C:\Users\Angel_Code\.config\opencode\skills\generador-informes-offline\SKILL.md` | Patrones de HTML monolítico offline, accesibilidad, impresión y pie obligatorio. |
| `find-skills` | global | Descubrir e instalar skills de apoyo. |

## Cómo aplicarlas sin inflar el resultado

- `unslop` + `frontend-design`: el acento de la app se usa en acciones y momentos clave; el fondo papel y las tarjetas limpias sostienen el contenido. Nada de degradados morados, emojis ni etiquetas en mayúsculas con tracking.
- `rams`: antes de entregar, revisa contraste, foco visible, alt, reflow a 320 px y que no sobre nada decorativo.
- `choreograph` + `animate`: cada transición del video tiene una razón (entra el dispositivo, cambia la captura, aparece el QR). Nada de rebotes, giros ni zooms bruscos.
- `positioning`: el pitch y el bloque de posicionamiento salen del marco; si un campo no tiene evidencia, queda "Pendiente de confirmar".

## Nota sobre nombres

`positioning-messaging` no existía en el repositorio de skills de Lenny; la skill real instalada es `positioning`. No inventes nombres de skills: verifica con `find-skills` o `npx skills add ... -p`.
