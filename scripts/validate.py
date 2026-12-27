#!/usr/bin/env python3
"""Valida los entregables: HTML offline, QR, videos y QA visual en navegador.

Uso:
  python validate.py --salida salida --datos datos.json --formatos all --ffprobe ruta/ffprobe

Genera validacion/reporte.md y validacion/resultado.json. Sale con codigo 1 si algo falla.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FORMATOS = {
    "9:16": {"archivo": "video-9x16.mp4", "ancho": 1080, "alto": 1920, "poster": "poster-9x16.jpg"},
    "16:9": {"archivo": "video-16x9.mp4", "ancho": 1920, "alto": 1080, "poster": "poster-16x9.jpg"},
    "1:1": {"archivo": "video-1x1.mp4", "ancho": 1080, "alto": 1080, "poster": "poster-1x1.jpg"},
}
CANDIDATOS_CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
]
CANDIDATOS_FFPROBE = [
    r"C:\ffmpeg\bin\ffprobe.exe",
    r"C:\Program Files\ffmpeg\bin\ffprobe.exe",
]


def buscar(explicito, env, nombres, candidatos):
    if explicito and Path(explicito).is_file():
        return str(Path(explicito).resolve())
    if env and os.environ.get(env) and Path(os.environ[env]).is_file():
        return os.environ[env]
    for n in nombres:
        r = shutil.which(n)
        if r:
            return r
    for c in candidatos:
        if Path(c).is_file():
            return c
    return None


class Resultado:
    def __init__(self):
        self.items = []

    def add(self, grupo: str, check: str, ok: bool | None, detalle: str = ""):
        self.items.append({"grupo": grupo, "check": check, "ok": ok, "detalle": detalle})

    def fallos(self):
        return [i for i in self.items if i["ok"] is False]

    def omitidos(self):
        return [i for i in self.items if i["ok"] is None]


def extraer_attr(tag: str, attr: str) -> str | None:
    m = re.search(rf"\b{attr}\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", tag, re.I)
    if not m:
        return None
    return m.group(1).strip("\"'")


def validar_html(r: Resultado, html_path: Path) -> None:
    grupo = html_path.name
    if not html_path.is_file():
        r.add(grupo, "El archivo existe", False, str(html_path))
        return
    contenido = html_path.read_text(encoding="utf-8")
    r.add(grupo, "El archivo existe", True, f"{len(contenido.encode('utf-8')) / 1024:.0f} KB")
    r.add(grupo, "Doctype y lang=es", bool(re.search(r"<!DOCTYPE html>", contenido, re.I) and re.search(r'<html[^>]*\blang="es"', contenido, re.I)))
    r.add(grupo, "Meta charset, viewport y title", all(x in contenido for x in ['charset="utf-8"', 'name="viewport"', "<title>"]))
    n_h1 = len(re.findall(r"<h1\b", contenido, re.I))
    r.add(grupo, "Un solo h1", n_h1 == 1, f"h1={n_h1}")
    r.add(grupo, "Skip link y main#contenido", 'class="skip-link" href="#contenido"' in contenido and 'id="contenido"' in contenido)
    r.add(grupo, "Pie obligatorio con contacto", "<footer" in contenido and "site-footer" in contenido and "Contacto" in contenido and "Todos los derechos reservados" in contenido)

    # Recursos externos
    externos = []
    for m in re.finditer(r"<([a-zA-Z0-9]+)\b[^>]*>", contenido):
        tag = m.group(0)
        nombre = m.group(1).lower()
        if nombre in {"img", "script", "iframe", "video", "audio", "source", "embed", "object", "track", "input"}:
            for attr in ("src", "srcset", "poster", "data"):
                valor = extraer_attr(tag, attr)
                if valor and re.match(r"(?i)^(https?:)?//", valor):
                    externos.append(f"<{nombre} {attr}>")
        if nombre == "link":
            href = extraer_attr(tag, "href") or ""
            if re.match(r"(?i)^(https?:)?//", href):
                externos.append("<link href>")
            if 'rel="stylesheet"' in tag.lower() or "rel='stylesheet'" in tag.lower():
                externos.append("<link rel=stylesheet>")
    if re.search(r"@import\b", contenido, re.I):
        externos.append("@import")
    for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)", contenido, re.I):
        if re.match(r"(?i)^(https?:)?//", m.group(1).strip()):
            externos.append("CSS url(http)")
    r.add(grupo, "Sin recursos externos (CSS, JS, fuentes, imagenes)", not externos, ", ".join(sorted(set(externos))[:6]))
    r.add(grupo, "CSS incrustado en <style>", "<style>" in contenido and "@media print" in contenido)
    r.add(grupo, "Sin scripts (contenido legible sin JS)", not re.search(r"<script\b", contenido, re.I))
    r.add(grupo, "Sin iframes, objects ni embeds", not re.search(r"<(iframe|object|embed)\b", contenido, re.I))

    imgs = re.findall(r"<img\b[^>]*>", contenido, re.I)
    sin_alt = [t[:80] for t in imgs if extraer_attr(t, "alt") is None]
    r.add(grupo, "Todas las imagenes tienen alt", not sin_alt, f"{len(imgs)} imagenes, sin alt: {len(sin_alt)}")
    data_imgs = [t for t in imgs if (extraer_attr(t, "src") or "").startswith("data:image/")]
    r.add(grupo, "Imagenes incrustadas como data: URI", len(data_imgs) == len(imgs) and len(imgs) > 0, f"data: {len(data_imgs)}/{len(imgs)}")
    r.add(grupo, "QR incrustado con texto alternativo", any("Código QR" in (extraer_attr(t, "alt") or "") for t in data_imgs))

    ids = set(re.findall(r'\bid="([^"]+)"', contenido))
    anclas = [a for a in re.findall(r'href="#([^"]*)"', contenido) if a]
    rotas = [a for a in anclas if a not in ids]
    r.add(grupo, "Anclas internas resueltas", not rotas, ", ".join(rotas[:6]))

    marcadores = [m for m in ["%%", "{{", "}}", "TODO", "lorem ipsum", "undefined", "[object Object]", ">None<"] if m in contenido]
    r.add(grupo, "Sin marcadores de plantilla ni valores sin rellenar", not marcadores, ", ".join(marcadores))
    rutas = re.findall(r"(?i)(?:[a-z]:\\\\|[a-z]:/users/|file:///)", contenido)
    r.add(grupo, "Sin rutas locales ni file:// en el HTML", not rutas, ", ".join(rutas[:3]))
    r.add(grupo, "Sin enlaces mailto/tel vacios", not re.search(r'href="(?:mailto|tel):"', contenido))


def validar_qr(r: Resultado, datos: dict, qr_path: Path) -> None:
    grupo = "QR y APK"
    apk = datos.get("apk") or {}
    url = (apk.get("url") or "").strip()
    r.add(grupo, "URL de APK en HTTPS", url.startswith("https://"), url[:80])
    r.add(grupo, "QR existe", qr_path.is_file(), str(qr_path))
    for campo in ["version", "tamano", "content_type", "sha256", "validado"]:
        r.add(grupo, f"Dato de APK validado: {campo}", bool(str(apk.get(campo) or "").strip()), str(apk.get(campo) or "")[:60])
    if qr_path.is_file():
        node = shutil.which("node")
        if not node:
            r.add(grupo, "QR decodificado coincide con la URL", None, "node no disponible")
            return
        proc = subprocess.run([node, str(AQUI / "qr_decode.mjs"), str(qr_path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        try:
            dec = json.loads(proc.stdout.strip().splitlines()[-1])
        except Exception:
            dec = {"ok": False, "error": (proc.stderr or proc.stdout or "sin salida")[:200]}
        coincide = bool(dec.get("ok")) and dec.get("data") == url and bool(url)
        r.add(grupo, "QR decodificado coincide exactamente con la URL", coincide, (dec.get("data") or dec.get("error") or "")[:100])


def validar_videos(r: Resultado, salida: Path, formatos: list[str], ffprobe: str | None, dur_min: float, dur_max: float) -> None:
    grupo = "Videos"
    if not ffprobe:
        r.add(grupo, "ffprobe disponible", False, "Pasa --ffprobe o define FFPROBE_BIN")
        return
    r.add(grupo, "ffprobe disponible", True, ffprobe)
    for fmt in formatos:
        cfg = FORMATOS[fmt]
        mp4 = salida / cfg["archivo"]
        if not mp4.is_file():
            r.add(grupo, f"{fmt}: archivo existe", False, cfg["archivo"])
            continue
        r.add(grupo, f"{fmt}: archivo existe", True, f"{mp4.stat().st_size / (1024 * 1024):.1f} MB")
        proc = subprocess.run([ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        try:
            info = json.loads(proc.stdout)
        except Exception:
            r.add(grupo, f"{fmt}: ffprobe legible", False, (proc.stderr or "")[:160])
            continue
        streams = info.get("streams") or []
        v = next((s for s in streams if s.get("codec_type") == "video"), None)
        a = [s for s in streams if s.get("codec_type") == "audio"]
        if not v:
            r.add(grupo, f"{fmt}: pista de video", False, "sin video")
            continue
        r.add(grupo, f"{fmt}: resolucion {cfg['ancho']}x{cfg['alto']}", int(v.get("width", 0)) == cfg["ancho"] and int(v.get("height", 0)) == cfg["alto"], f"{v.get('width')}x{v.get('height')}")
        r.add(grupo, f"{fmt}: codec H.264", v.get("codec_name") == "h264", str(v.get("codec_name")))
        fps = v.get("avg_frame_rate") or v.get("r_frame_rate") or ""
        fps_ok = fps in ("30/1", "30")
        if not fps_ok and re.fullmatch(r"\d+/\d+", fps):
            num, den = fps.split("/")
            fps_ok = den != "0" and abs(int(num) / int(den) - 30) < 0.05
        r.add(grupo, f"{fmt}: 30 fps", fps_ok, f"{fps} (r_frame_rate={v.get('r_frame_rate')})")
        r.add(grupo, f"{fmt}: pix_fmt yuv420p", v.get("pix_fmt") == "yuv420p", str(v.get("pix_fmt")))
        duracion = float(info.get("format", {}).get("duration") or v.get("duration") or 0)
        r.add(grupo, f"{fmt}: duracion entre {dur_min:g}s y {dur_max:g}s", dur_min <= duracion <= dur_max, f"{duracion:.2f}s")
        if a:
            r.add(grupo, f"{fmt}: audio AAC si existe", a[0].get("codec_name") == "aac", str(a[0].get("codec_name")))
        else:
            r.add(grupo, f"{fmt}: sin pista de audio (por defecto)", True, "sin audio")
        poster = salida / cfg["poster"]
        r.add(grupo, f"{fmt}: poster existe", poster.is_file(), cfg["poster"] if poster.is_file() else "falta")
    r.add(grupo, "poster.jpg principal existe", (salida / "poster.jpg").is_file(), "poster.jpg")


def qa_navegador(r: Resultado, salida: Path, htmls: list[Path], chrome: str | None) -> None:
    grupo = "QA navegador"
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        r.add(grupo, "Playwright Python disponible", None, "pip install playwright (QA omitido)")
        return
    qa_dir = salida / "validacion" / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    viewports = [(1440, 900), (768, 1024), (320, 640)]
    js_medir = """() => {
      function rgb(c){ const m = c.match(/rgba?\\(([^)]+)\\)/); if(!m) return null; const p = m[1].split(',').map(parseFloat); return {r:p[0], g:p[1], b:p[2], a:p.length>3?p[3]:1}; }
      function lum(c){ const f = v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }; return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); }
      function fondo(el){ let e=el; while(e){ const c=rgb(getComputedStyle(e).backgroundColor); if(c && c.a>0.5) return c; e=e.parentElement; } return {r:255,g:255,b:255,a:1}; }
      function ratio(el){ const fg=rgb(getComputedStyle(el).color); const bg=fondo(el); if(!fg) return null; const a=lum(fg), b=lum(bg); return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05); }
      const sels = ['body', '.hero .lead', '.btn-primario', '.card p', '.section-head p', '.shot-caption', '.qr-copy span', '.site-footer p'];
      const out = [];
      for (const s of sels) { const el = document.querySelector(s); if (el) { const rect = el.getBoundingClientRect(); if (rect.width > 0 && rect.height > 0) { const t = ratio(el); if (t !== null) out.push({sel:s, ratio: Math.round(t*100)/100}); } } }
      const imgs = Array.from(document.images).map(i => ({alt:i.alt, ok: i.complete && i.naturalWidth>0, w:i.naturalWidth}));
      return {
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        titulo: document.title,
        imgs,
        contrastes: out,
        h1: document.querySelectorAll('h1').length,
        footer: !!document.querySelector('footer.site-footer')
      };
    }"""
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, headless=True) if chrome else p.chromium.launch(headless=True)
        r.add(grupo, "Navegador lanzado", True, "Chrome del sistema" if chrome else "Chromium de Playwright")
        for html in htmls:
            if not html.is_file():
                continue
            for w, h in viewports:
                ctx = browser.new_context(viewport={"width": w, "height": h}, offline=True)
                page = ctx.new_page()
                externas, errores = [], []
                page.on("request", lambda req: externas.append(req.url) if not req.url.startswith(("file://", "data:", "blob:")) else None)
                page.on("pageerror", lambda err: errores.append(str(err)))
                page.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
                try:
                    page.goto(html.as_uri(), wait_until="load", timeout=20000)
                    page.evaluate("() => document.querySelectorAll('img[loading=lazy]').forEach(i => { i.loading = 'eager'; })")
                    page.wait_for_timeout(350)
                    m = page.evaluate(js_medir)
                except Exception as err:
                    r.add(grupo, f"{html.name} @ {w}px: carga offline", False, str(err)[:160])
                    ctx.close()
                    continue
                r.add(grupo, f"{html.name} @ {w}px: carga offline sin peticiones externas", not externas and not errores, f"externas={len(externas)} errores={len(errores)}")
                r.add(grupo, f"{html.name} @ {w}px: sin desbordamiento horizontal", m.get("overflow", 99) <= 1, f"scrollWidth-innerWidth={m.get('overflow')}")
                imgs_malas = [i["alt"] for i in m.get("imgs", []) if not i["ok"]]
                r.add(grupo, f"{html.name} @ {w}px: imagenes cargadas offline", not imgs_malas, f"{len(m.get('imgs', []))} imagenes" + (f", malas: {len(imgs_malas)}" if imgs_malas else ""))
                if w == 1440:
                    bajos = [f"{c['sel']}={c['ratio']}" for c in m.get("contrastes", []) if c["ratio"] < 4.5]
                    r.add(grupo, f"{html.name}: contraste de texto >= 4.5:1", not bajos, ", ".join(bajos[:6]) if bajos else "ok")
                page.screenshot(path=str(qa_dir / f"{html.stem}-{w}.png"), full_page=True)
                ctx.close()
        browser.close()


def escribir_reporte(r: Resultado, salida: Path, datos: dict) -> None:
    val = salida / "validacion"
    val.mkdir(parents=True, exist_ok=True)
    resumen = {
        "ok": not r.fallos(),
        "fecha": __import__("datetime").date.today().isoformat(),
        "app": (datos.get("app") or {}).get("nombre"),
        "version": (datos.get("app") or {}).get("version"),
        "total": len(r.items),
        "pasados": sum(1 for i in r.items if i["ok"] is True),
        "fallidos": len(r.fallos()),
        "omitidos": len(r.omitidos()),
        "items": r.items,
    }
    (val / "resultado.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    lineas = [
        f"# Validación de entregables — {resumen['app'] or 'App'} {resumen['version'] or ''}".strip(),
        "",
        f"Fecha: {resumen['fecha']}",
        "",
        f"**Resultado: {'APROBADO' if resumen['ok'] else 'CON FALLOS'}** — {resumen['pasados']} pasan, {resumen['fallidos']} fallan, {resumen['omitidos']} omitidos de {resumen['total']} comprobaciones.",
        "",
        "| Grupo | Comprobación | Estado | Detalle |",
        "| --- | --- | --- | --- |",
    ]
    for i in r.items:
        estado = "Pasa" if i["ok"] is True else ("Falla" if i["ok"] is False else "Omitido")
        detalle = str(i.get("detalle") or "").replace("|", "\\|").replace("\n", " ")[:160]
        lineas.append(f"| {i['grupo']} | {i['check']} | {estado} | {detalle} |")
    lineas += ["", "## Evidencia", "", "- `validacion/qr-apk.json`: validación de URL, Content-Type, tamaño, manifiesto y decodificación del QR.", "- `validacion/qa/`: capturas del HTML final a 1440, 768 y 320 px.", "- `validacion/pendientes.json`: datos que faltan por confirmar."]
    (val / "reporte.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Valida HTML offline, QR, videos y QA visual.")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--datos", default=None, help="datos.json (por defecto: salida/../datos.json si existe)")
    ap.add_argument("--formatos", default="all")
    ap.add_argument("--ffprobe", default=None)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--sin-navegador", action="store_true")
    ap.add_argument("--exigir-navegador", action="store_true")
    ap.add_argument("--min-dur", type=float, default=11.5)
    ap.add_argument("--max-dur", type=float, default=12.5)
    args = ap.parse_args()

    salida = Path(args.salida).resolve()
    datos_path = Path(args.datos).resolve() if args.datos else (salida.parent / "datos.json")
    datos = json.loads(datos_path.read_text(encoding="utf-8")) if datos_path.is_file() else {}
    formatos = list(FORMATOS.keys()) if args.formatos.strip().lower() == "all" else [f.strip() for f in args.formatos.split(",") if f.strip()]
    ffprobe = buscar(args.ffprobe, "FFPROBE_BIN", ["ffprobe"], CANDIDATOS_FFPROBE)
    chrome = buscar(args.chrome, "CHROME_PATH", ["google-chrome", "chromium", "chromium-browser"], CANDIDATOS_CHROME)

    r = Resultado()
    htmls = [salida / "ficha-cliente.html", salida / "kit-comercial.html"]
    for h in htmls:
        validar_html(r, h)
    validar_qr(r, datos, salida / "qr-apk.png")
    validar_videos(r, salida, formatos, ffprobe, args.min_dur, args.max_dur)
    if not args.sin_navegador:
        qa_navegador(r, salida, htmls, chrome)
    if args.exigir_navegador and any(i["ok"] is None and i["grupo"] == "QA navegador" for i in r.items):
        r.add("QA navegador", "QA exigido", False, "Playwright no estuvo disponible")
    escribir_reporte(r, salida, datos)
    resumen = {"ok": not r.fallos(), "pasados": sum(1 for i in r.items if i["ok"] is True), "fallidos": len(r.fallos()), "omitidos": len(r.omitidos()), "reporte": str(salida / "validacion" / "reporte.md")}
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    for f in r.fallos():
        print(f"FALLA [{f['grupo']}] {f['check']}: {f['detalle']}", file=sys.stderr)
    return 0 if resumen["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
