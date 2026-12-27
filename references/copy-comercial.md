# Copy comercial

## Principio

Cada frase debe poder señalarse en el repo, en una captura o en una respuesta del usuario. Si no hay respaldo, no se escribe: se marca "Pendiente de confirmar". El copy vende un resultado concreto, no una lista de tecnologías.

## Orden de trabajo

1. **Problema.** Escríbelo como lo diría el cliente, en presente y con una escena reconocible ("al final del día nadie sabe cuánto se cobró").
2. **Público.** Quién es, cuántos son, qué hace hoy. Evita "todas las empresas".
3. **Propuesta de valor.** Una o dos frases: verbo + resultado + diferenciador. Sin superlativos.
4. **Posicionamiento.** Usa la skill `positioning` (o su marco) como guía:
   - Para: segmento concreto.
   - Es: categoría que el cliente ya entiende.
   - Hace: resultado principal.
   - A diferencia de: alternativa real (cuaderno, planilla, agenda genérica).
   - Prueba: evidencia disponible (demo, captura, dato). Si no hay prueba, "Pendiente de confirmar".
5. **Beneficios.** Tres o cuatro, en palabras del cliente. Cada uno con una frase de detalle. No repitas funciones con otro nombre.
6. **Funciones.** Título corto, qué hace en una frase, captura real y `alt` descriptivo. El orden es el del guion de demo.
7. **Cómo funciona.** Tres pasos con verbo en imperativo o tercera persona.
8. **Precio.** Solo si está confirmado. Plan, importe, periodo, nota (prueba mínima, IVA, permanencia) y qué incluye. Si falta, no se inventa rango ni "desde".
9. **Objeciones.** Las cuatro frases que más frenan la venta, con respuesta breve y sin defensiva.
10. **Textos listos.** WhatsApp (60–80 palabras, una pregunta de cierre), email (asunto + cuerpo de 120 palabras) y redes (1–2 frases con llamada a la acción). Usa marcadores `[nombre]`, `[vendedor]` solo donde el vendedor deba personalizar.

## Reglas de estilo

- Español claro, frases de 20 palabras o menos. Voz activa.
- Beneficio antes que función. "Cobra antes de salir" gana a "Incluye módulo de pagos con tres medios".
- Cero superlativos vacíos: "el mejor", "revolucionario", "líder", "único en el mercado".
- Cero promesas no verificadas: horarios de soporte, SLA, certificaciones, integraciones, número de clientes.
- Cifras con su fuente. Moneda y formato consistentes en todo el documento.
- No uses testimonios ni logos de clientes sin autorización expresa.
- No inventes urgencia ("últimos cupos") ni descuentos.

## Qué va en cada documento

| Sección | `ficha-cliente.html` | `kit-comercial.html` |
| --- | --- | --- |
| Hero con promesa y captura | Sí | Sí, enfoque interno |
| Problema y público | Sí, en resumen | Sí, con detalle |
| Propuesta de valor | Sí | Sí |
| Beneficios | Sí | Sí |
| Funciones con capturas | Sí | Sí (con qué decir) |
| Cómo funciona | Sí | No (lo cubre el guion) |
| Guion de demo | No | Sí, paso a paso con captura |
| Precio | Sí | Sí, con nota de no improvisar |
| Objeciones | No | Sí |
| Textos listos | No | Sí |
| FAQ | No | Sí |
| Descarga y verificación del APK | Sí, con QR | Sí, con QR y datos técnicos |
| Pendientes | Sí, rotulados | Sí, rotulados |

## Tratamiento de pendientes

- En ficha de cliente: "Pendiente de confirmar con el equipo de producto." o "Las condiciones comerciales se confirman con el equipo de ventas."
- En kit interno: "Falta este dato en el repositorio: pídelo al responsable de producto."
- Lista completa en `validacion/pendientes.json` (requeridos y opcionales).

## Ejemplos de mejora

| Débil | Mejor |
| --- | --- |
| "App innovadora con tecnología de punta" | "Abre la app a las 8 y ya sabe su ruta: 5 visitas y la siguiente a las 09:30." |
| "Módulo de cobros multicanal" | "Registra el cobro frente al cliente y el total del día sube al instante." |
| "Solución integral para pymes" | "Para técnicos independientes y pymes de 3 a 15 técnicos que cobran en terreno." |
| "No tienes que preocuparte por la planilla" | "Cierras el día sin pasar el cuaderno a planilla por la noche." |
