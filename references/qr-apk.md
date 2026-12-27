# QR de APK y validación

## Qué hace `make_qr.py`

1. **Valida la URL.**
   - Esquema `https` obligatorio.
   - Dominio público con punto; rechaza `localhost`, `127.0.0.1` y variantes locales.
2. **Descarga el APK** con `User-Agent` identificable, siguiendo redirecciones (timeout 90 s por defecto, máximo 300 MB configurable con `--max-mb`).
   - Exige HTTP 200.
   - `Content-Type` debe ser `application/vnd.android.package-archive`, `application/octet-stream`, `application/zip` o `binary/octet-stream`.
   - Si hay `Content-Length`, el total descargado debe coincidir exactamente.
   - Tamaño mínimo 10 000 bytes.
3. **Inspecciona el archivo.**
   - Debe abrir como ZIP válido y pasar `testzip()`.
   - Debe contener `AndroidManifest.xml`.
   - Si `apk.version` está definido, la cadena debe aparecer en `AndroidManifest.xml` (se busca en UTF-8 y UTF-16LE). El manifiesto binario de AXML guarda las cadenas en UTF-16LE; por eso se revisan ambas codificaciones.
4. **Calcula SHA-256** del archivo descargado y el tamaño legible (por ejemplo `12,3 MB` en formato es-ES).
5. **Genera `qr-apk.png`** con el paquete Python `qrcode` (corrección de errores M, `box_size=14`, borde 4, salida PNG pura con `pypng`, sin Pillow obligatorio).
6. **Decodifica el QR** con `node scripts/qr_decode.mjs qr-apk.png` (jsQR + pngjs embebidos) y exige que el texto sea idéntico a la URL.
7. **Escribe el reporte** `validacion/qr-apk.json` y, si se pasó `--datos`, actualiza `apk` en `datos.json` con `tamano`, `content_type`, `nombre_archivo`, `sha256`, `validado`, `url` y `version`.

El APK se descarga en una carpeta temporal y se borra al terminar. El APK nunca se incrusta en los manuales ni se copia a la carpeta de salida.

## Uso

```bash
python scripts/make_qr.py --datos APP/datos.json --datos-salida APP/datos.json \
  --qr APP/qr-apk.png --reporte APP/validacion/qr-apk.json --timeout 240
```

Alternativa sin `datos.json`:

```bash
python scripts/make_qr.py --url "https://dominio/app.apk" --version "1.19.0" --qr qr-apk.png
```

Opciones: `--timeout` segundos, `--max-mb` tamaño máximo, `--sin-descarga` (no recomendado: falla porque no puede validar contenido).

## Reporte `qr-apk.json`

```json
{
  "ok": true,
  "url": "https://...",
  "version_esperada": "1.19.0",
  "fecha": "2026-12-27",
  "errores": [],
  "http": { "final_url": "...", "content_type": "application/vnd.android.package-archive", "content_length": "12922313", "bytes": 12922313 },
  "apk": { "paquete": "AndroidManifest.xml", "entradas": 123, "version_en_manifiesto": "1.19.0" },
  "sha256": "...",
  "nombre_archivo": "app.apk",
  "tamano": "12,3 MB",
  "content_type": "application/vnd.android.package-archive",
  "version": "1.19.0",
  "validado": "2026-12-27",
  "qr": { "archivo": "...", "decodificado": "https://...", "ok": true, "error": null }
}
```

## Errores frecuentes y solución

| Error | Causa | Solución |
| --- | --- | --- |
| `La URL del APK debe usar HTTPS` | URL `http://` | Publica el APK en HTTPS. |
| `Content-Type no es de APK` | La URL devuelve HTML (página de Drive, login, tienda) | Usa el enlace directo al archivo; en Drive, el enlace de descarga directa no sirve si exige confirmación. |
| `HTTP 404` / `403` | URL mal escrita o privada | Confirma que el enlace es público (sin sesión). |
| `La version esperada no aparece en AndroidManifest.xml` | `apk.version` no coincide con el APK o la URL apunta a otra build | Corrige la versión o publica la build correcta. |
| `El archivo no es un ZIP/APK valido` | La descarga devolvió un error disfrazado | Revisa el enlace directo. |
| `No se pudo conectar` / timeout | Red lenta | Sube `--timeout` (por ejemplo 300) y reintenta. |
| `El QR decodificado no coincide con la URL` | Bug o corrupción del PNG | Regenera el QR y valida de nuevo. |
| `node no esta disponible` | Falta Node | Instala Node 18+; sin él no se puede verificar el QR. |

## Reglas

- Un solo destino: la URL HTTPS exacta del APK. No uses acortadores ni páginas intermedias salvo que el usuario los pida y valide; si se usa, el QR contiene esa URL y debe poder descargar el APK.
- El QR es para Android. Si la app es solo iOS, no generes QR de APK: indica que no aplica y, si el usuario lo pide, un QR alternativo a la ficha de App Store con su propia validación.
- Si el APK de ejemplo pertenece a un tercero (por ejemplo F-Droid), dilo en `apk.nota` y en la entrega. No presentes ese APK como la app del usuario.
- El tamaño del reporte y el SHA-256 son evidencia de integridad. Muéstralos en el kit y en la ficha (la ficha solo muestra tamaño, versión, validado y nota; el kit añade Content-Type, archivo y SHA-256).
