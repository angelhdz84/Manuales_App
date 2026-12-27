#!/usr/bin/env python3
"""Comprueba el entorno necesario para manual-app-comercial.

Uso:
  python check_entorno.py [--json]

Requeridos: Python 3.10+, Node 18+, Chrome/Edge/Chromium, ffmpeg, ffprobe,
paquetes Python qrcode, pypng y playwright.
Opcionales: pyyaml, colorama, pillow.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

CANDIDATOS_NAVEGADOR = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]
CANDIDATOS_FFMPEG = [r"C:\ffmpeg\bin\ffmpeg.exe", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"]
CANDIDATOS_FFPROBE = [r"C:\ffmpeg\bin\ffprobe.exe", r"C:\Program Files\ffmpeg\bin\ffprobe.exe"]


def _version_cmd(cmd: list[str], patron: str | None = None) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
    except Exception:
        return None
    texto = (out.stdout or out.stderr or "").strip()
    if not texto:
        return None
    if patron:
        import re

        m = re.search(patron, texto)
        return m.group(1) if m else texto.splitlines()[0][:60]
    return texto.splitlines()[0][:60]


def _encontrar(explicito_env: str, nombres: list[str], candidatos: list[str]) -> str | None:
    valor = os.environ.get(explicito_env)
    if valor and Path(valor).is_file():
        return str(Path(valor))
    for n in nombres:
        r = shutil.which(n)
        if r:
            return r
    for c in candidatos:
        if Path(c).is_file():
            return c
    return None


def _mayor_igual(version: str | None, minimo: tuple[int, ...]) -> bool:
    if not version:
        return False
    partes = []
    for p in version.split("."):
        digitos = "".join(ch for ch in p if ch.isdigit())
        if not digitos:
            break
        partes.append(int(digitos))
    return tuple(partes) >= minimo


def main() -> int:
    ap = argparse.ArgumentParser(description="Comprueba dependencias de manual-app-comercial.")
    ap.add_argument("--json", action="store_true", help="Salida solo JSON")
    args = ap.parse_args()

    items: list[dict] = []

    def add(nombre: str, ok: bool, detalle: str, requerido: bool = True, sugerencia: str = ""):
        items.append({"nombre": nombre, "ok": bool(ok), "requerido": requerido, "detalle": detalle, "sugerencia": sugerencia if not ok else ""})

    py_ver = platform.python_version()
    add("Python 3.10+", _mayor_igual(py_ver, (3, 10)), py_ver, True, "Instala Python 3.10 o superior.")

    node = shutil.which("node")
    node_ver = _version_cmd([node, "--version"], r"v?(\d+\.\d+\.\d+)") if node else None
    add("Node 18+", bool(node) and _mayor_igual(node_ver, (18, 0, 0)), f"{node_ver or 'no encontrado'} ({node or 'sin ruta'})", True, "Instala Node 18+ para decodificar el QR.")

    nav = _encontrar("CHROME_PATH", ["google-chrome", "chromium", "chromium-browser"], CANDIDATOS_NAVEGADOR)
    add("Chrome / Edge / Chromium", bool(nav), nav or "no encontrado", True, "Instala Chrome o Edge, o define CHROME_PATH.")

    ffmpeg = _encontrar("FFMPEG_BIN", ["ffmpeg"], CANDIDATOS_FFMPEG)
    ff_ver = _version_cmd([ffmpeg, "-version"], r"ffmpeg version\s+(\S+)") if ffmpeg else None
    add("ffmpeg", bool(ffmpeg), f"{ff_ver or 'no encontrado'} ({ffmpeg or 'sin ruta'})", True, "Instala ffmpeg o define FFMPEG_BIN; pasa --ffmpeg a make_video.py.")
    ffprobe = _encontrar("FFPROBE_BIN", ["ffprobe"], CANDIDATOS_FFPROBE)
    add("ffprobe", bool(ffprobe), ffprobe or "no encontrado", True, "Instala ffprobe o define FFPROBE_BIN; pasa --ffprobe a validate.py.")

    for modulo, paquete, requerido, sugerencia in [
        ("qrcode", "qrcode", True, "python -m pip install qrcode pypng"),
        ("png", "pypng", True, "python -m pip install qrcode pypng"),
        ("playwright", "playwright", True, "python -m pip install playwright"),
        ("yaml", "pyyaml", False, "python -m pip install pyyaml"),
        ("colorama", "colorama", False, "python -m pip install colorama"),
        ("PIL", "pillow", False, "python -m pip install pillow"),
    ]:
        ok = importlib.util.find_spec(modulo) is not None
        detalle = "instalado" if ok else "no instalado"
        if ok and modulo == "PIL":
            try:
                import PIL

                detalle = f"Pillow {PIL.__version__}"
            except Exception:
                detalle = "instalado (revisa la instalación)"
        add(f"Python: {paquete}", ok, detalle, requerido, sugerencia)

    bases_pw = [os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or "", str(Path.home() / "AppData" / "Local" / "ms-playwright"), str(Path.home() / ".cache" / "ms-playwright"), str(Path.home() / "Library" / "Caches" / "ms-playwright")]
    pw_ffmpeg = None
    for base in [b for b in bases_pw if b and Path(b).is_dir()]:
        encontrados = sorted(Path(base).glob("ffmpeg-*"))
        for carpeta in encontrados:
            exes = [p for p in carpeta.iterdir() if p.is_file() and p.name.lower().startswith("ffmpeg")]
            if exes:
                pw_ffmpeg = str(exes[0])
                break
        if pw_ffmpeg:
            break
    add("ffmpeg de Playwright (grabar video)", bool(pw_ffmpeg), pw_ffmpeg or "no encontrado", True, "python -m playwright install ffmpeg (la grabacion de video no usa el ffmpeg del sistema).")

    if importlib.util.find_spec("playwright") is not None:
        detalle_pw = "instalado"
        try:
            import playwright  # noqa: F401
            from importlib.metadata import version

            detalle_pw = f"Playwright {version('playwright')}"
        except Exception as err:
            add("Python: playwright (importable)", False, f"error al importar: {err}", True, "Reinstala playwright: python -m pip install --force-reinstall playwright")
        else:
            add("Python: playwright (importable)", True, detalle_pw, True)
            extra = "Se usará Chrome/Edge del sistema (no hace falta playwright install)." if nav else "Ejecuta: python -m playwright install chromium"
            add("Navegador para Playwright", bool(nav), nav or "sin navegador del sistema", False, extra)

    qr_vendor = Path(__file__).resolve().parent / "_vendor" / "qr" / "jsQR.js"
    add("jsQR vendorizado", qr_vendor.is_file(), str(qr_vendor.name if qr_vendor.is_file() else "falta"), True, "Restaura scripts/_vendor/qr/ desde el paquete de la skill.")

    requeridos_ok = all(i["ok"] for i in items if i["requerido"])
    resumen = {"ok": requeridos_ok, "plataforma": platform.platform(), "items": items}
    if args.json:
        print(json.dumps(resumen, ensure_ascii=False, indent=2))
    else:
        print(f"Entorno {'OK' if requeridos_ok else 'INCOMPLETO'} — {platform.platform()}")
        for i in items:
            marca = "OK " if i["ok"] else ("FALTA" if i["requerido"] else "opcional")
            linea = f"  [{marca}] {i['nombre']}: {i['detalle']}"
            print(linea)
            if i["sugerencia"] and not i["ok"]:
                print(f"         -> {i['sugerencia']}")
        print(json.dumps({"ok": requeridos_ok}, ensure_ascii=False))
    return 0 if requeridos_ok else 1


if __name__ == "__main__":
    sys.exit(main())
