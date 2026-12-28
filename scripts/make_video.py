#!/usr/bin/env python3
"""Graba el video comercial desde video.html con Playwright y lo codifica con ffmpeg.

Uso:
  python make_video.py --datos datos.json --capturas capturas --qr qr-apk.png --salida salida --formatos all
  python make_video.py ... --formatos 9:16,16:9,1:1 --duracion 22 --audio licencia-musica.mp3

Formatos: 9:16 (1080x1920), 16:9 (1920x1080), 1:1 (1080x1080). 30 fps, H.264, yuv420p.
Sin --audio el video sale sin pista de sonido. La musica o voz debe tener licencia del usuario.
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PLANTILLA = AQUI.parent / "assets" / "plantilla" / "video.html"

FORMATOS = {
    "9:16": {"clase": "9x16", "ancho": 1080, "alto": 1920, "archivo": "video-9x16.mp4", "poster": "poster-9x16.jpg"},
    "16:9": {"clase": "16x9", "ancho": 1920, "alto": 1080, "archivo": "video-16x9.mp4", "poster": "poster-16x9.jpg"},
    "1:1": {"clase": "1x1", "ancho": 1080, "alto": 1080, "archivo": "video-1x1.mp4", "poster": "poster-1x1.jpg"},
}
CANDIDATOS_CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def data_uri(ruta: Path) -> str | None:
    if not ruta or not ruta.is_file():
        return None
    mime = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
    if ruta.suffix.lower() == ".webp":
        mime = "image/webp"
    return f"data:{mime};base64," + base64.b64encode(ruta.read_bytes()).decode("ascii")


def hex_valido(valor, respaldo):
    import re

    return valor if isinstance(valor, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", valor) else respaldo


def mezclar_con_blanco(hexcolor: str, cantidad: float = 0.88) -> str:
    r, g, b = (int(hexcolor[i : i + 2], 16) for i in (1, 3, 5))
    mezcla = [round(c + (255 - c) * cantidad) for c in (r, g, b)]
    return "#{:02x}{:02x}{:02x}".format(*mezcla)


def buscar_ejecutable(explicito: str | None, variable_env: str, nombres: list[str], candidatos: list[str]) -> str | None:
    if explicito and Path(explicito).is_file():
        return str(Path(explicito).resolve())
    if os.environ.get(variable_env) and Path(os.environ[variable_env]).is_file():
        return os.environ[variable_env]
    for nombre in nombres:
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    for c in candidatos:
        if Path(c).is_file():
            return c
    return None


def buscar_ffmpeg(explicito: str | None) -> str | None:
    return buscar_ejecutable(
        explicito,
        "FFMPEG_BIN",
        ["ffmpeg"],
        [r"C:\ffmpeg\bin\ffmpeg.exe", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"],
    )


def construir_datos(datos: dict, capturas_dir: Path, qr_path: Path) -> dict:
    app = datos.get("app") or {}
    com = datos.get("comercial") or {}
    capturas = [c for c in (datos.get("capturas") or []) if isinstance(c, dict)]
    por_archivo = {c.get("archivo"): c for c in capturas}
    items: list[dict] = []
    usados: set[str] = set()
    for f in com.get("funciones") or []:
        if not isinstance(f, dict) or not f.get("captura"):
            continue
        archivo = Path(str(f.get("captura"))).name
        if archivo in usados:
            continue
        uri = data_uri(capturas_dir / archivo)
        if uri:
            items.append({"titulo": f.get("titulo") or "", "texto": f.get("texto") or "", "captura": uri})
            usados.add(archivo)
        if len(items) == 3:
            break
    if len(items) < 3:
        for c in capturas:
            archivo = c.get("archivo")
            if not archivo or Path(str(archivo)).name in usados:
                continue
            uri = data_uri(capturas_dir / Path(str(archivo)).name)
            if not uri:
                continue
            items.append({"titulo": c.get("titulo") or "", "texto": c.get("texto") or "", "captura": uri})
            usados.add(Path(str(archivo)).name)
            if len(items) == 3:
                break
    if not items:
        raise SystemExit("No hay capturas disponibles para el video. Ejecuta la captura primero.")
    qr_uri = data_uri(qr_path)
    if not qr_uri:
        raise SystemExit(f"No existe el QR: {qr_path}. Genera qr-apk.png con make_qr.py.")
    color = app.get("color") or {}
    acento = hex_valido(color.get("acento"), "#0e6b5c")
    return {
        "app": {
            "nombre": app.get("nombre") or "",
            "version": app.get("version") or "",
            "plataforma": app.get("plataforma") or "Android",
        },
        "tagline": app.get("tagline") or "",
        "descripcion": app.get("descripcion_corta") or app.get("descripcion") or "",
        "items": items,
        "qr": qr_uri,
        "url": (datos.get("apk") or {}).get("url") or "",
        "acento": acento,
        "acentoSuave": mezclar_con_blanco(acento, 0.88),
        "fondo": hex_valido(color.get("fondo"), "#f6f4ef"),
        "tinta": hex_valido(color.get("tinta"), "#1c1b18"),
    }


def duracion_video(ffmpeg: str, archivo: Path) -> float | None:
    """Duracion del webm grabado por Playwright, usando ffprobe o ffmpeg."""
    ffprobe = os.environ.get("FFPROBE_BIN")
    candidatos = [ffprobe] if ffprobe else []
    hermano = Path(ffmpeg).with_name("ffprobe.exe" if os.name == "nt" else "ffprobe")
    candidatos += [str(hermano), shutil.which("ffprobe")]
    for exe in [c for c in candidatos if c and Path(c).is_file()]:
        proc = subprocess.run([exe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(archivo)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        try:
            return float(proc.stdout.strip().splitlines()[0])
        except Exception:
            continue
    return None


def npx_ffmpeg(ffmpeg: str, entrada: Path, salida: Path, ancho: int, alto: int, duracion: float, poster: Path, audio: Path | None, crf: int, inicio: float = 0.0) -> None:
    vf = (
        f"scale={ancho}:{alto}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"pad={ancho}:{alto}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"fps=30,format=yuv420p"
    )
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    if inicio > 0:
        cmd += ["-ss", f"{inicio:.3f}"]
    cmd += ["-i", str(entrada)]
    if audio:
        cmd += ["-stream_loop", "-1", "-i", str(audio)]
    cmd += ["-t", f"{duracion:g}", "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio:
        fade_out = max(0.8, duracion - 1.6)
        af = f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out:.3f}:d=1.6,loudnorm=I=-18:TP=-1.5:LRA=11,apad"
        cmd += ["-map", "0:v:0", "-map", "1:a:0", "-af", af, "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"]
    else:
        cmd += ["-an"]
    cmd += [str(salida)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise SystemExit("ffmpeg fallo al codificar " + salida.name + ":\n" + (proc.stderr or proc.stdout)[-1200:])
    poster_seg = duracion * 0.47
    cmd_poster = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{poster_seg:.3f}", "-i", str(salida), "-frames:v", "1", "-q:v", "2", str(poster)]
    proc = subprocess.run(cmd_poster, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise SystemExit("ffmpeg fallo al crear el poster " + poster.name + ":\n" + (proc.stderr or proc.stdout)[-600:])


def main() -> int:
    ap = argparse.ArgumentParser(description="Graba y codifica el video comercial en 9:16, 16:9 y 1:1.")
    ap.add_argument("--datos", required=True)
    ap.add_argument("--capturas", default=None, help="Carpeta de capturas (por defecto: capturas/ junto a datos.json)")
    ap.add_argument("--qr", default=None, help="PNG del QR (por defecto: qr-apk.png junto a datos.json)")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--formatos", default="all", help="all o lista separada por comas: 9:16,16:9,1:1")
    ap.add_argument("--duracion", type=float, default=22.0)
    ap.add_argument("--audio", default=None, help="Archivo de musica/voz con licencia (opcional; se mezcla con fundido y normalizacion)")
    ap.add_argument("--ffmpeg", default=None)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--solo-fuente", action="store_true", help="Solo genera el HTML fuente, sin grabar")
    args = ap.parse_args()

    datos_path = Path(args.datos).resolve()
    datos = json.loads(datos_path.read_text(encoding="utf-8"))
    capturas_dir = Path(args.capturas).resolve() if args.capturas else datos_path.parent / "capturas"
    qr_path = Path(args.qr).resolve() if args.qr else datos_path.parent / "qr-apk.png"
    salida = Path(args.salida).resolve()
    val_dir = salida / "validacion"
    val_dir.mkdir(parents=True, exist_ok=True)

    if args.formatos.strip().lower() == "all":
        elegidos = list(FORMATOS.keys())
    else:
        elegidos = [f.strip() for f in args.formatos.split(",") if f.strip()]
        desconocidos = [f for f in elegidos if f not in FORMATOS]
        if desconocidos:
            raise SystemExit("Formato no soportado: " + ", ".join(desconocidos) + ". Usa 9:16, 16:9 o 1:1.")

    video_data = construir_datos(datos, capturas_dir, qr_path)
    plantilla = PLANTILLA.read_text(encoding="utf-8")
    fuente = plantilla.replace("</head>", "<script>window.__VIDEO_DATA__ = " + json.dumps(video_data, ensure_ascii=False).replace("</", "<\\/") + ";</script>\n</head>", 1)
    fuente_path = val_dir / "video-fuente.html"
    fuente_path.write_text(fuente, encoding="utf-8")
    if args.solo_fuente:
        print(json.dumps({"ok": True, "fuente": str(fuente_path)}, ensure_ascii=False))
        return 0

    audio = Path(args.audio).resolve() if args.audio else None
    if audio and not audio.is_file():
        raise SystemExit(f"No existe el audio: {audio}")

    ffmpeg = buscar_ffmpeg(args.ffmpeg)
    if not ffmpeg:
        raise SystemExit("No se encontro ffmpeg. Pasa --ffmpeg o define FFMPEG_BIN.")
    chrome = buscar_ejecutable(args.chrome, "CHROME_PATH", ["google-chrome", "chromium", "chromium-browser"], CANDIDATOS_CHROME)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as err:
        raise SystemExit("Falta playwright para Python: pip install playwright") from err

    resultados = []
    with sync_playwright() as p:
        lanzar_args = ["--force-device-scale-factor=1", "--hide-scrollbars", "--force-color-profile=srgb"]
        browser = p.chromium.launch(executable_path=chrome, headless=True, args=lanzar_args) if chrome else p.chromium.launch(headless=True, args=lanzar_args)
        for fmt in elegidos:
            cfg = FORMATOS[fmt]
            w, h = cfg["ancho"], cfg["alto"]
            tmp = Path(tempfile.mkdtemp(prefix=f"video-{cfg['clase']}-"))
            ini = time.time()
            context = browser.new_context(
                viewport={"width": w, "height": h},
                screen={"width": w, "height": h},
                device_scale_factor=1,
                record_video_dir=str(tmp),
                record_video_size={"width": w, "height": h},
            )
            page = context.new_page()
            url = fuente_path.as_uri() + f"?formato={cfg['clase']}&duracion={args.duracion:g}"
            page.goto(url, wait_until="load")
            page.wait_for_function("window.__ready === true", timeout=30000)
            page.wait_for_timeout(int(args.duracion * 1000) + 400)
            context.close()
            webms = sorted(tmp.glob("*.webm"), key=lambda x: x.stat().st_mtime)
            if not webms:
                raise SystemExit("Playwright no genero el video para " + fmt)
            # Playwright empieza el webm cuando la pagina pinta; la animacion arranca en
            # ese mismo instante. El webm trae ~1.5 s de cola estable al final que -t recorta.
            total_webm = duracion_video(ffmpeg, webms[0])
            inicio = 0.0
            salida_mp4 = salida / cfg["archivo"]
            npx_ffmpeg(ffmpeg, webms[0], salida_mp4, w, h, args.duracion, salida / cfg["poster"], audio, args.crf, inicio)
            shutil.rmtree(tmp, ignore_errors=True)
            resultados.append({"formato": fmt, "archivo": str(salida_mp4), "ancho": w, "alto": h, "duracion": args.duracion, "segundos": round(time.time() - ini, 1), "audio": bool(audio), "audio_archivo": audio.name if audio else None, "bytes": salida_mp4.stat().st_size, "webm_segundos": round(total_webm, 2) if total_webm else None, "recorte_inicio": round(inicio, 2)})
            print(f"OK {fmt}: {salida_mp4.name} ({salida_mp4.stat().st_size / 1024:.0f} KB, {resultados[-1]['segundos']} s)", file=sys.stderr)
        browser.close()

    poster = salida / "poster.jpg"
    shutil.copyfile(salida / FORMATOS[elegidos[0]]["poster"], poster)
    print(json.dumps({"ok": True, "videos": resultados, "poster": str(poster), "fuente": str(fuente_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
