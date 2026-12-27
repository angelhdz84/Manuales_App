#!/usr/bin/env python3
"""Captura capturas de una app web local con Playwright (respaldo reproducible de Playwright MCP).

Uso:
  python capture_screens.py --plan plan-capturas.json --salida capturas/

Formato del plan:
{
  "base_url": "http://127.0.0.1:5173",
  "viewport": {"width": 390, "height": 844},
  "device_scale_factor": 2,
  "is_mobile": true,
  "has_touch": true,
  "espera_ms": 300,
  "pasos": [
    {"accion": "goto", "ruta": "/", "esperar": "#app"},
    {"accion": "click", "selector": "[data-tab=cobros]"},
    {"accion": "wait", "ms": 250},
    {"accion": "screenshot", "archivo": "03-cobros.png", "full_page": false},
    {"accion": "fill", "selector": "#buscar", "texto": "Aurora"},
    {"accion": "press", "selector": "#buscar", "tecla": "Enter"}
  ]
}
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

CANDIDATOS_CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
]


def buscar_chrome(explicito: str | None) -> str | None:
    if explicito and Path(explicito).is_file():
        return explicito
    if os.environ.get("CHROME_PATH") and Path(os.environ["CHROME_PATH"]).is_file():
        return os.environ["CHROME_PATH"]
    for nombre in ("google-chrome", "chromium", "chromium-browser"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    for c in CANDIDATOS_CHROME:
        if Path(c).is_file():
            return c
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Ejecuta un plan de captura con Playwright.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--chrome", default=None)
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).resolve().read_text(encoding="utf-8"))
    salida = Path(args.salida).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    base = (plan.get("base_url") or "").rstrip("/")
    vp = plan.get("viewport") or {"width": 390, "height": 844}
    espera = int(plan.get("espera_ms") or 250)
    timeout = int(plan.get("timeout_ms") or 15000)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as err:
        raise SystemExit("Falta playwright para Python: pip install playwright") from err

    chrome = buscar_chrome(args.chrome)
    creadas: list[str] = []
    consola: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, headless=True) if chrome else p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": int(vp.get("width", 390)), "height": int(vp.get("height", 844))},
            device_scale_factor=float(plan.get("device_scale_factor") or 1),
            is_mobile=bool(plan.get("is_mobile", False)),
            has_touch=bool(plan.get("has_touch", False)),
            locale=plan.get("locale") or "es-ES",
            color_scheme=plan.get("color_scheme") or "light",
        )
        page = context.new_page()
        page.set_default_timeout(timeout)
        page.on("console", lambda m: consola.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda err: consola.append(f"pageerror: {err}"))
        for i, paso in enumerate(plan.get("pasos") or []):
            accion = paso.get("accion")
            if accion == "goto":
                ruta = paso.get("ruta") or "/"
                url = ruta if ruta.startswith(("http://", "https://", "file://")) else base + ("" if ruta.startswith("/") else "/") + ruta
                page.goto(url, wait_until=paso.get("wait_until") or "networkidle")
                if paso.get("esperar"):
                    page.wait_for_selector(paso["esperar"])
            elif accion == "click":
                page.locator(paso["selector"]).first.click()
            elif accion == "fill":
                page.locator(paso["selector"]).first.fill(str(paso.get("texto") or ""))
            elif accion == "press":
                page.locator(paso["selector"]).first.press(paso.get("tecla") or "Enter")
            elif accion == "wait":
                page.wait_for_timeout(int(paso.get("ms") or espera))
            elif accion == "wait_for":
                page.wait_for_selector(paso["selector"], state=paso.get("estado") or "visible")
            elif accion == "scroll":
                page.mouse.wheel(0, int(paso.get("y") or 400))
            elif accion == "screenshot":
                page.wait_for_timeout(int(paso.get("espera_ms") or espera))
                archivo = salida / Path(paso.get("archivo") or f"captura-{i:02d}.png").name
                if archivo.suffix.lower() != ".png":
                    archivo = archivo.with_suffix(".png")
                page.screenshot(path=str(archivo), full_page=bool(paso.get("full_page", False)), animations="disabled", caret="hide")
                creadas.append(str(archivo))
            else:
                raise SystemExit(f"Paso {i}: accion no soportada {accion!r}")
        context.close()
        browser.close()
    print(json.dumps({"ok": True, "capturas": creadas, "consola": consola[:20]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
