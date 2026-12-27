#!/usr/bin/env python3
"""Valida la URL del APK, genera qr-apk.png y comprueba que el QR se decodifica.

Uso:
  python make_qr.py --datos datos.json --datos-salida datos.json --qr salida/qr-apk.png --reporte salida/validacion/qr-apk.json
  python make_qr.py --url https://... --version 1.4.0 --qr qr-apk.png

Comprobaciones:
- URL HTTPS, respuesta 200 tras redirecciones, sin pagina HTML de error.
- Content-Type de APK (o application/octet-stream / zip), tamano medido, SHA-256.
- ZIP valido con AndroidManifest.xml; la version esperada aparece en el manifiesto.
- El PNG del QR se decodifica con jsQR y coincide exactamente con la URL.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TIPOS_APK = {
    "application/vnd.android.package-archive",
    "application/octet-stream",
    "application/zip",
    "binary/octet-stream",
}
UA = "Mozilla/5.0 (compatible; manual-app-comercial-validator/1.0)"


class FalloValidacion(Exception):
    pass


def tamano_legible(n: int) -> str:
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB".replace(".", ",")
    return f"{n / 1024:.0f} KB"


def cabecera(headers, nombre: str) -> str:
    return (headers.get(nombre) or "").strip()


def validar_url(url: str) -> None:
    from urllib.parse import urlparse

    u = urlparse(url)
    if u.scheme != "https":
        raise FalloValidacion("La URL del APK debe usar HTTPS")
    if not u.hostname or "." not in u.hostname or u.hostname in {"localhost", "127.0.0.1"}:
        raise FalloValidacion("La URL del APK debe apuntar a un dominio publico")


def descargar(url: str, destino: Path, timeout: float, max_bytes: int) -> tuple[dict, str]:
    peticion = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as resp:
            estado = resp.status
            final_url = resp.geturl()
            headers = resp.headers
            tipo = cabecera(headers, "Content-Type").split(";")[0].strip().lower()
            largo = cabecera(headers, "Content-Length")
            if estado != 200:
                raise FalloValidacion(f"Respuesta HTTP {estado}")
            if tipo not in TIPOS_APK:
                raise FalloValidacion(f"Content-Type no es de APK: {tipo or 'ausente'}")
            total = 0
            with open(destino, "wb") as f:
                while True:
                    bloque = resp.read(256 * 1024)
                    if not bloque:
                        break
                    total += len(bloque)
                    if total > max_bytes:
                        raise FalloValidacion(f"El archivo supera el limite de {max_bytes // (1024 * 1024)} MB")
                    f.write(bloque)
    except urllib.error.HTTPError as err:
        raise FalloValidacion(f"HTTP {err.code} al descargar el APK") from err
    except urllib.error.URLError as err:
        raise FalloValidacion(f"No se pudo conectar: {err.reason}") from err
    except TimeoutError as err:
        raise FalloValidacion("Tiempo de espera agotado al descargar el APK") from err
    if total < 10_000:
        raise FalloValidacion("El archivo descargado es demasiado pequeno para ser un APK")
    if largo and largo.isdigit() and abs(int(largo) - total) > 0:
        raise FalloValidacion(f"Tamano no coincide con Content-Length ({largo} vs {total})")
    info = {
        "final_url": final_url,
        "content_type": tipo,
        "content_length": largo,
        "bytes": total,
        "etag": cabecera(headers, "ETag"),
        "last_modified": cabecera(headers, "Last-Modified"),
    }
    return info, final_url


def inspeccionar_apk(ruta: Path, version_esperada: str | None) -> dict:
    try:
        with zipfile.ZipFile(ruta) as z:
            nombres = z.namelist()
            if "AndroidManifest.xml" not in nombres:
                raise FalloValidacion("El ZIP no contiene AndroidManifest.xml: no parece un APK")
            malo = z.testzip()
            if malo:
                raise FalloValidacion(f"Entrada ZIP corrupta: {malo}")
            manifiesto = z.read("AndroidManifest.xml")
    except zipfile.BadZipFile as err:
        raise FalloValidacion("El archivo no es un ZIP/APK valido") from err
    texto_utf8 = manifiesto.decode("utf-8", errors="ignore")
    texto_utf16 = manifiesto.decode("utf-16-le", errors="ignore")
    version_en_manifiesto = None
    if version_esperada:
        if version_esperada in texto_utf8 or version_esperada in texto_utf16:
            version_en_manifiesto = version_esperada
        else:
            raise FalloValidacion(f"La version esperada {version_esperada!r} no aparece en AndroidManifest.xml")
    return {"paquete": "AndroidManifest.xml", "entradas": len(nombres), "version_en_manifiesto": version_en_manifiesto}


def generar_qr(url: str, salida: Path) -> None:
    try:
        import qrcode
        import qrcode.image.pure
    except ImportError as err:
        raise FalloValidacion("Falta el paquete Python 'qrcode' (pip install qrcode pypng)") from err
    salida.parent.mkdir(parents=True, exist_ok=True)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=14, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.pure.PyPNGImage, fill_color="black", back_color="white")
    img.save(str(salida))


def decodificar_qr(png: Path) -> dict:
    node = shutil.which("node")
    if not node:
        return {"ok": False, "omitido": True, "error": "node no esta disponible para decodificar"}
    script = AQUI / "qr_decode.mjs"
    proc = subprocess.run([node, str(script), str(png)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"ok": False, "error": (proc.stderr or proc.stdout or "sin salida").strip()[:300]}


def main() -> int:
    ap = argparse.ArgumentParser(description="Valida APK, genera QR y verifica su decodificacion.")
    ap.add_argument("--datos", help="datos.json de entrada (lee apk.url y apk.version)")
    ap.add_argument("--datos-salida", help="datos.json a actualizar con los datos validados (opcional)")
    ap.add_argument("--url", help="URL del APK (alternativa a --datos)")
    ap.add_argument("--version", help="Version esperada del APK (alternativa a --datos)")
    ap.add_argument("--qr", required=True, help="Ruta del PNG de salida")
    ap.add_argument("--reporte", default=None, help="Ruta del JSON de validacion (por defecto: validacion/qr-apk.json junto al QR)")
    ap.add_argument("--timeout", type=float, default=90, help="Timeout de red en segundos")
    ap.add_argument("--max-mb", type=int, default=300, help="Tamano maximo del APK en MB")
    ap.add_argument("--sin-descarga", action="store_true", help="Solo cabeceras y QR (no valida contenido del APK)")
    args = ap.parse_args()

    datos = {}
    datos_path = None
    if args.datos:
        datos_path = Path(args.datos).resolve()
        datos = json.loads(datos_path.read_text(encoding="utf-8"))
    apk = datos.get("apk") or {}
    url = (args.url or apk.get("url") or "").strip()
    version = (args.version or apk.get("version") or "").strip() or None
    qr_path = Path(args.qr).resolve()
    reporte_path = Path(args.reporte).resolve() if args.reporte else qr_path.parent / "validacion" / "qr-apk.json"

    reporte: dict = {"ok": False, "url": url, "version_esperada": version, "fecha": date.today().isoformat(), "errores": []}
    try:
        validar_url(url)
        tmp_dir = Path(tempfile.mkdtemp(prefix="qr-apk-"))
        try:
            if args.sin_descarga:
                raise FalloValidacion("--sin-descarga no permite validar el contenido del APK")
            apk_tmp = tmp_dir / "archivo.apk"
            info, _ = descargar(url, apk_tmp, args.timeout, args.max_mb * 1024 * 1024)
            reporte["http"] = info
            nombre_archivo = Path(info["final_url"].split("?")[0]).name or "app.apk"
            reporte["apk"] = inspeccionar_apk(apk_tmp, version)
            sha = hashlib.sha256()
            with open(apk_tmp, "rb") as f:
                for bloque in iter(lambda: f.read(1024 * 1024), b""):
                    sha.update(bloque)
            reporte["sha256"] = sha.hexdigest()
            reporte["nombre_archivo"] = nombre_archivo
            reporte["tamano"] = tamano_legible(info["bytes"])
            reporte["content_type"] = info["content_type"]
            reporte["version"] = version
            reporte["validado"] = reporte["fecha"]
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        generar_qr(url, qr_path)
        dec = decodificar_qr(qr_path)
        reporte["qr"] = {"archivo": str(qr_path), "decodificado": dec.get("data"), "ok": bool(dec.get("ok")), "error": dec.get("error")}
        if dec.get("omitido"):
            reporte["errores"].append("No se pudo decodificar el QR: " + str(dec.get("error")))
        elif not dec.get("ok") or dec.get("data") != url:
            reporte["errores"].append("El QR decodificado no coincide con la URL")
        if reporte["errores"]:
            raise FalloValidacion("; ".join(reporte["errores"]))
        reporte["ok"] = True
    except FalloValidacion as err:
        reporte["errores"].append(str(err))
        reporte["ok"] = False

    reporte_path.parent.mkdir(parents=True, exist_ok=True)
    reporte_path.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")

    if reporte["ok"] and (args.datos_salida or args.datos):
        destino_datos = Path(args.datos_salida).resolve() if args.datos_salida else datos_path
        actualizados = {
            "url": url,
            "version": version,
            "tamano": reporte["tamano"],
            "content_type": reporte["content_type"],
            "nombre_archivo": reporte["nombre_archivo"],
            "sha256": reporte["sha256"],
            "validado": reporte["validado"],
        }
        datos.setdefault("apk", {})
        datos["apk"].update({k: v for k, v in actualizados.items() if v})
        destino_datos.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"ok": reporte["ok"], "errores": reporte["errores"], "reporte": str(reporte_path), "qr": str(qr_path) if qr_path.is_file() else None, "sha256": reporte.get("sha256"), "tamano": reporte.get("tamano")}, ensure_ascii=False, indent=2))
    return 0 if reporte["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
