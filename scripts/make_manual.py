#!/usr/bin/env python3
"""Genera ficha-cliente.html y kit-comercial.html: HTML monolitico, offline, sin JS.

Uso:
  python make_manual.py --datos datos.json --capturas capturas --qr qr-apk.png --salida salida [--strict]

Reglas:
- Todo el CSS, las imagenes y el QR se incrustan en el HTML (data: URI). Cero recursos externos.
- Nada se inventa: los datos ausentes se renderizan como "Pendiente de confirmar"
  y se listan en validacion/pendientes.json. Con --strict, un requerido ausente sale con codigo 1.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import re
import sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PLANTILLA = AQUI.parent / "assets" / "plantilla"

ICONOS = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "wallet": '<path d="M20 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0 0 4h15a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5"/><path d="M16 13h.01"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "map-pin": '<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M8 17v-5M13 17V8M18 17v-8"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/>',
    "download": '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>',
    "qr": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v.01M14 20v.01M20 20v.01M20 17v.01M17 17v.01"/>',
    "phone": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 2 .7 2.9a2 2 0 0 1-.5 2.1L8 10a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.9.6 2.9.7a2 2 0 0 1 1.7 2Z"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    "layers": '<path d="m12 2 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5M3 17l9 5 9-5"/>',
    "camera": '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3Z"/><circle cx="12" cy="13" r="3"/>',
    "route": '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h6a4 4 0 0 0 0-8H10a4 4 0 0 1 0-8h6"/>',
}


def e(valor) -> str:
    return html.escape("" if valor is None else str(valor), quote=True)


def texto(valor) -> str:
    return valor.strip() if isinstance(valor, str) else ""


def lista(valor) -> list:
    return valor if isinstance(valor, list) else []


def icono(nombre: str, clase: str = "icon") -> str:
    trazo = ICONOS.get(nombre, ICONOS["check"])
    return (
        f'<span class="{clase}" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
        f"{trazo}</svg></span>"
    )


def svg_icono_suelto(nombre: str) -> str:
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f"{ICONOS.get(nombre, ICONOS['check'])}</svg>"
    )


def data_uri(ruta: Path) -> str | None:
    if not ruta or not ruta.is_file():
        return None
    mime = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
    if ruta.suffix.lower() == ".webp":
        mime = "image/webp"
    datos = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{datos}"


def hex_valido(valor: str | None, respaldo: str) -> str:
    return valor if isinstance(valor, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", valor) else respaldo


def luminancia(hexcolor: str) -> float:
    r, g, b = (int(hexcolor[i : i + 2], 16) / 255 for i in (1, 3, 5))
    canales = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]


def mezclar_con_blanco(hexcolor: str, cantidad: float = 0.88) -> str:
    r, g, b = (int(hexcolor[i : i + 2], 16) for i in (1, 3, 5))
    mezcla = [round(c + (255 - c) * cantidad) for c in (r, g, b)]
    return "#{:02x}{:02x}{:02x}".format(*mezcla)


def iniciales(nombre: str) -> str:
    partes = [p for p in re.split(r"\s+", texto(nombre)) if p]
    if not partes:
        return "App"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[1][0]).upper()


class Manual:
    def __init__(self, datos: dict, capturas_dir: Path, qr_path: Path | None):
        self.d = datos
        self.app = datos.get("app") or {}
        self.com = datos.get("comercial") or {}
        self.apk = datos.get("apk") or {}
        self.pc = datos.get("pc") if isinstance(datos.get("pc"), dict) else {}
        self.contacto = datos.get("contacto") or {}
        self.marca = datos.get("marca") or {}
        self.capturas_dir = capturas_dir
        self.qr_path = qr_path
        self.capturas = {c.get("archivo"): c for c in lista(datos.get("capturas")) if isinstance(c, dict)}
        self.cache_imgs: dict[str, str | None] = {}
        self.pendientes_requeridos: list[str] = []
        self.pendientes_opcionales: list[str] = []
        self.css = (PLANTILLA / "base.css").read_text(encoding="utf-8")
        self.acento = hex_valido((self.app.get("color") or {}).get("acento"), "#0e6b5c")
        self.fondo = hex_valido((self.app.get("color") or {}).get("fondo"), "#f6f4ef")
        self.tinta = hex_valido((self.app.get("color") or {}).get("tinta"), "#1c1b18")
        self.acento_texto = "#ffffff" if luminancia(self.acento) < 0.42 else "#141414"
        self.acento_suave = mezclar_con_blanco(self.acento, 0.88)

    # ---------- datos ----------
    def img_captura(self, archivo: str | None) -> str | None:
        if not archivo:
            return None
        if archivo in self.cache_imgs:
            return self.cache_imgs[archivo]
        nombre = Path(str(archivo)).name
        uri = data_uri(self.capturas_dir / nombre)
        self.cache_imgs[archivo] = uri
        return uri

    def qr_uri(self) -> str | None:
        return data_uri(self.qr_path) if self.qr_path else None

    def req(self, valor, etiqueta: str) -> str:
        t = texto(valor) if isinstance(valor, str) else ""
        if not t:
            self.pendientes_requeridos.append(etiqueta)
        return t

    def opt(self, valor, etiqueta: str) -> str:
        t = texto(valor) if isinstance(valor, str) else ""
        if not t:
            self.pendientes_opcionales.append(etiqueta)
        return t

    def validar(self) -> None:
        self.req(self.app.get("nombre"), "app.nombre")
        self.req(self.app.get("tagline"), "app.tagline")
        self.req(self.app.get("version"), "app.version")
        self.req(self.app.get("plataforma"), "app.plataforma")
        self.req(self.com.get("problema"), "comercial.problema")
        self.req(self.com.get("publico"), "comercial.publico")
        self.req(self.com.get("propuesta_valor"), "comercial.propuesta_valor")
        self.req(self.apk.get("url"), "apk.url")
        self.req(self.contacto.get("empresa"), "contacto.empresa")
        if not (texto(self.contacto.get("email")) or texto(self.contacto.get("telefono")) or texto(self.contacto.get("whatsapp")) or texto(self.contacto.get("web"))):
            self.pendientes_requeridos.append("contacto.email | contacto.telefono | contacto.whatsapp | contacto.web (al menos uno)")
        if self.pc and not texto(self.pc.get("url")):
            self.pendientes_opcionales.append("pc.url")
        if not lista(self.com.get("funciones")):
            self.pendientes_requeridos.append("comercial.funciones (al menos una)")
        if not lista(self.d.get("capturas")):
            self.pendientes_requeridos.append("capturas (al menos una)")
        for i, f in enumerate(lista(self.com.get("funciones"))):
            if isinstance(f, dict) and f.get("captura") and not self.img_captura(f.get("captura")):
                self.pendientes_opcionales.append(f"comercial.funciones[{i}].captura: no existe {f.get('captura')}")
        for clave, etiqueta in [
            ("beneficios", "comercial.beneficios"),
            ("como_funciona", "comercial.como_funciona"),
            ("guion_demo", "comercial.guion_demo"),
            ("objeciones", "comercial.objeciones"),
            ("preguntas_frecuentes", "comercial.preguntas_frecuentes"),
            ("diferenciadores", "comercial.diferenciadores"),
        ]:
            if not lista(self.com.get(clave)):
                self.pendientes_opcionales.append(etiqueta)
        if not isinstance(self.com.get("precio"), dict) or not texto((self.com.get("precio") or {}).get("importe")):
            self.pendientes_opcionales.append("comercial.precio")
        if not self.qr_uri():
            self.pendientes_requeridos.append("qr-apk.png (genera el QR con make_qr.py)")
        for etiqueta in ("elevator_pitch", "posicionamiento", "textos"):
            if not self.com.get(etiqueta):
                self.pendientes_opcionales.append(f"comercial.{etiqueta}")
        if not texto(self.marca.get("autor")):
            self.pendientes_opcionales.append("marca.autor")

    # ---------- piezas comunes ----------
    def marca_html(self, href: str = "#") -> str:
        logo = (self.app.get("logo") or {}).get("imagen") if isinstance(self.app.get("logo"), dict) else None
        if logo:
            ruta = Path(logo)
            if not ruta.is_absolute():
                ruta = self.capturas_dir / ruta
            uri = data_uri(ruta)
        else:
            uri = None
        mark = f'<img src="{uri}" alt="" width="32" height="32">' if uri else e(iniciales(texto(self.app.get("nombre"))))
        return f'<a class="brand" href="{e(href)}"><span class="brand-mark" aria-hidden="true">{mark}</span><span>{e(texto(self.app.get("nombre")) or "App")}</span></a>'

    def estilos(self) -> str:
        return (
            f":root{{--acento:{self.acento};--acento-texto:{self.acento_texto};--acento-suave:{self.acento_suave};"
            f"--fondo:{self.fondo};--tinta:{self.tinta};}}"
        )

    def head(self, titulo: str, descripcion: str) -> str:
        return (
            "<!DOCTYPE html>\n"
            '<html lang="es">\n<head>\n'
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{e(titulo)}</title>\n"
            f'<meta name="description" content="{e(descripcion)}">\n'
            f'<meta name="author" content="{e(texto(self.marca.get("autor")) or texto(self.contacto.get("empresa")))}">\n'
            f'<meta name="generator" content="manual-app-comercial">\n'
            f"<style>{self.css}\n{self.estilos()}</style>\n"
            "</head>\n"
        )

    def topbar(self, nav: list[tuple[str, str]], etiqueta: str) -> str:
        enlaces = "".join(f'<a href="#{e(ancla)}">{e(titulo)}</a>' for ancla, titulo in nav)
        nav_html = f'<nav class="topnav" aria-label="Secciones">{"".join(enlaces)}</nav>' if enlaces else ""
        return (
            '<header class="topbar"><div class="wrap topbar-inner">'
            f"{self.marca_html('#inicio')}{nav_html}"
            f'<span class="doc-tag">{e(etiqueta)}</span>'
            "</div></header>"
        )

    def pendiente(self, texto_pendiente: str) -> str:
        return (
            '<div class="pending" role="note">'
            f"<strong>Pendiente de confirmar.</strong> {e(texto_pendiente)}"
            "</div>"
        )

    def bloque_precio(self, interno: bool) -> str:
        precio = self.com.get("precio") if isinstance(self.com.get("precio"), dict) else None
        if not precio or not texto(precio.get("importe")):
            return self.pendiente(
                "El precio no está documentado. Pídelo al responsable del producto antes de compartir una cifra."
                if interno
                else "Las condiciones comerciales se confirman con el equipo de ventas."
            )
        incluye = lista(precio.get("incluye"))
        lista_html = ""
        if incluye:
            items = "".join(
                f'<li aria-hidden="false">{svg_icono_suelto("check")}<span>{e(item)}</span></li>'
                if isinstance(item, str)
                else ""
                for item in incluye
            )
            lista_html = f'<ul class="price-list">{items}</ul>'
        plan = texto(precio.get("plan")) or "Precio"
        periodo = texto(precio.get("periodo"))
        nota = texto(precio.get("nota"))
        return (
            '<div class="price-card">'
            "<div>"
            f'<p class="price-plan">{e(plan)}</p>'
            f'<p class="price-amount">{e(texto(precio.get("importe")))}</p>'
            + (f'<p class="price-period">{e(periodo)}</p>' if periodo else "")
            + (f'<p class="price-note">{e(nota)}</p>' if nota else "")
            + "</div>"
            f"{lista_html}"
            "</div>"
        )

    def data_list(self, filas: list[tuple[str, str, bool]]) -> str:
        if not filas:
            return ""
        partes = []
        for k, v, mono in filas:
            clase = ' class="mono"' if mono else ""
            partes.append(f'<div class="data-row"><dt>{e(k)}</dt><dd{clase}>{e(v)}</dd></div>')
        return f'<dl class="data-list mt-24">{"".join(partes)}</dl>'

    def bloque_pc(self) -> str:
        pc = self.pc
        url = texto(pc.get("url"))
        if not url:
            return ""
        filas = []
        if texto(pc.get("version")):
            filas.append(("Versión", texto(pc.get("version")), False))
        if texto(pc.get("tamano")):
            filas.append(("Tamaño", texto(pc.get("tamano")), False))
        if texto(pc.get("content_type")):
            filas.append(("Content-Type", texto(pc.get("content_type")), True))
        if texto(pc.get("nombre_archivo")):
            filas.append(("Archivo", texto(pc.get("nombre_archivo")), True))
        if texto(pc.get("sha256")):
            filas.append(("SHA-256", texto(pc.get("sha256")), True))
        if texto(pc.get("validado")):
            filas.append(("Validado", texto(pc.get("validado")), False))
        if texto(pc.get("nota")):
            filas.append(("Nota", texto(pc.get("nota")), False))
        descripcion = texto(pc.get("descripcion"))
        return (
            '<div class="platform-block">'
            f'<h3>{icono("download", "icon icon-tinta")}<span>{e(texto(pc.get("etiqueta")) or "Windows")}</span></h3>'
            + (f'<p class="platform-note">{e(descripcion)}</p>' if descripcion else "")
            + f'<div class="actions"><a class="btn btn-secundario" href="{e(url)}" download>'
            f'{svg_icono_suelto("download")}<span>Descargar para {e(texto(pc.get("etiqueta")) or "Windows")}</span></a></div>'
            + self.data_list(filas)
            + "</div>"
        )

    def bloque_descarga(self, interno: bool) -> str:
        qr = self.qr_uri()
        url = texto(self.apk.get("url"))
        qr_card = (
            '<div class="qr-card">'
            + (
                f'<img src="{qr}" alt="Código QR para descargar el APK de {e(texto(self.app.get("nombre")))}" width="152" height="152">'
                if qr
                else ""
            )
            + "<div class=\"qr-copy\">"
            "<strong>Escanea para descargar el APK</strong>"
            "<span>Apunta la cámara del Android al código. Abre el enlace y permite la instalación desde esta fuente.</span>"
            f'<span class="url">{e(url) if url else "URL pendiente"}</span>'
            "</div></div>"
        )
        filas = []
        if texto(self.app.get("version")):
            filas.append(("Versión", texto(self.app.get("version")), False))
        if texto(self.apk.get("version")):
            filas.append(("Versión del APK", texto(self.apk.get("version")), False))
        if texto(self.apk.get("tamano")):
            filas.append(("Tamaño", texto(self.apk.get("tamano")), False))
        if texto(self.apk.get("content_type")):
            filas.append(("Content-Type", texto(self.apk.get("content_type")), True))
        if texto(self.apk.get("nombre_archivo")):
            filas.append(("Archivo", texto(self.apk.get("nombre_archivo")), True))
        if texto(self.apk.get("sha256")):
            filas.append(("SHA-256", texto(self.apk.get("sha256")), True))
        if texto(self.apk.get("validado")):
            filas.append(("Validado", texto(self.apk.get("validado")), False))
        if texto(self.apk.get("nota")):
            filas.append(("Nota", texto(self.apk.get("nota")), False))
        datos_html = self.data_list(filas)
        if url:
            boton = (
                f'<div class="actions"><a class="btn btn-secundario" href="{e(url)}" download>'
                f'{svg_icono_suelto("download")}<span>Descargar APK</span></a></div>'
            )
        else:
            boton = ""
        faltan = [
            etiqueta
            for etiqueta, valor in [
                ("comercial.precio", self.com.get("precio")),
                ("app.version", self.app.get("version")),
                ("apk.url", self.apk.get("url")),
            ]
            if not valor
        ]
        del faltan  # los pendientes globales ya se registran en validar()
        return f'<div class="download"><div>{qr_card}{boton}{datos_html}{self.bloque_pc()}</div><div>{self.bloque_contacto()}</div></div>'

    def bloque_contacto(self) -> str:
        lineas = []
        empresa = texto(self.contacto.get("empresa"))
        if empresa:
            lineas.append(f"<strong>{e(empresa)}</strong>")
        persona = " · ".join(v for v in [texto(self.contacto.get("persona")), texto(self.contacto.get("cargo"))] if v)
        if persona:
            lineas.append(e(persona))
        if texto(self.contacto.get("telefono")):
            lineas.append(f'Teléfono: <a href="tel:{e(re.sub(r"[^+0-9]", "", texto(self.contacto.get("telefono"))))}">{e(texto(self.contacto.get("telefono")))}</a>')
        if texto(self.contacto.get("whatsapp")):
            digitos = re.sub(r"\D", "", texto(self.contacto.get("whatsapp")))
            lineas.append(f'WhatsApp: <a href="https://wa.me/{e(digitos)}">{e(texto(self.contacto.get("whatsapp")))}</a>')
        if texto(self.contacto.get("email")):
            lineas.append(f'Email: <a href="mailto:{e(texto(self.contacto.get("email")))}">{e(texto(self.contacto.get("email")))}</a>')
        if texto(self.contacto.get("web")):
            lineas.append(f'Web: <a href="{e(texto(self.contacto.get("web")))}">{e(texto(self.contacto.get("web")))}</a>')
        return (
            '<div class="card">'
            + icono("phone", "icon icon-tinta")
            + "<h3>Hablemos</h3>"
            + "".join(f"<p>{linia}</p>" for linia in lineas)
            + "</div>"
        )

    def footer(self) -> str:
        empresa = texto(self.contacto.get("empresa")) or "Empresa"
        anio = texto(self.marca.get("anio")) or str(date.today().year)
        autor = texto(self.marca.get("autor")) or empresa
        contacto_lineas = []
        if texto(self.contacto.get("persona")):
            contacto_lineas.append(e(texto(self.contacto.get("persona"))))
        if texto(self.contacto.get("email")):
            contacto_lineas.append(f'<a href="mailto:{e(texto(self.contacto.get("email")))}">{e(texto(self.contacto.get("email")))}</a>')
        if texto(self.contacto.get("telefono")):
            contacto_lineas.append(e(texto(self.contacto.get("telefono"))))
        if texto(self.contacto.get("whatsapp")):
            digitos = re.sub(r"\D", "", texto(self.contacto.get("whatsapp")))
            contacto_lineas.append(f'WhatsApp: <a href="https://wa.me/{e(digitos)}">{e(texto(self.contacto.get("whatsapp")))}</a>')
        if texto(self.contacto.get("web")):
            contacto_lineas.append(f'<a href="{e(texto(self.contacto.get("web")))}">{e(texto(self.contacto.get("web")))}</a>')
        if not contacto_lineas:
            contacto_lineas.append("Datos de contacto pendientes")
        return (
            '<footer class="site-footer" id="contacto"><div class="wrap"><div class="footer-grid">'
            f'<div>{self.marca_html("#inicio")}<p class="mt-24">{e(texto(self.app.get("tagline")))}</p></div>'
            f'<div><h2>Contacto</h2><address>{"<br>".join(contacto_lineas)}</address></div>'
            f'<div><h2>Documento</h2><p>Preparado por {e(autor)}<br>{e(anio)} · Versión {e(texto(self.app.get("version")) or "sin versión")}</p></div>'
            "</div>"
            f'<div class="footer-legal"><span>© {e(anio)} {e(empresa)}. Todos los derechos reservados.</span>'
            "<span>HTML offline. Sin conexión ni recursos externos.</span></div>"
            "</div></footer>"
        )

    # ---------- secciones reutilizables ----------
    def seccion_head(self, num: str, titulo: str, intro: str = "", id_: str = "") -> str:
        id_attr = f' id="{e(id_)}"' if id_ else ""
        intro_html = f"<p>{e(intro)}</p>" if intro else ""
        return (
            f'<div class="section-head"{id_attr}><span class="section-num" aria-hidden="true">{e(num)}</span>'
            f"<div><h2>{e(titulo)}</h2>{intro_html}</div></div>"
        )

    def tarjetas_problema_publico(self, interno: bool) -> str:
        problema = self.opt(self.com.get("problema"), "comercial.problema")
        publico = self.opt(self.com.get("publico"), "comercial.publico")
        tarjetas = []
        for titulo, valor, ico in [("El problema", problema, "target"), ("Para quién es", publico, "users")]:
            if valor:
                tarjetas.append(f'<div class="card">{icono(ico)}<h3>{e(titulo)}</h3><p>{e(valor)}</p></div>')
            else:
                tarjetas.append(f'<div class="card">{icono(ico)}<h3>{e(titulo)}</h3><p class="muted">{e("Pendiente de confirmar con el equipo de producto." if not interno else "Falta este dato en el repositorio: pídelo al responsable de producto.")}</p></div>')
        return f'<div class="grid-2">{"".join(tarjetas)}</div>'

    def bloque_beneficios(self) -> str:
        beneficios = [b for b in lista(self.com.get("beneficios")) if isinstance(b, dict) and texto(b.get("titulo"))]
        if not beneficios:
            return self.pendiente("Los beneficios comerciales están pendientes de redactar y validar con producto.")
        items = []
        for b in beneficios:
            detalle = texto(b.get("texto"))
            items.append(
                f'<div class="benefit">{svg_icono_suelto("check")}<div><strong>{e(texto(b.get("titulo")))}</strong>'
                + (f"<span>{e(detalle)}</span>" if detalle else "")
                + "</div></div>"
            )
        return f'<div class="benefits">{"".join(items)}</div>'

    def bloque_funciones(self, con_capturas: bool = True) -> str:
        funciones = [f for f in lista(self.com.get("funciones")) if isinstance(f, dict) and texto(f.get("titulo"))]
        if not funciones:
            return self.pendiente("Las funciones clave están pendientes de documentar.")
        con_foto, sin_foto = [], []
        for f in funciones:
            uri = self.img_captura(f.get("captura")) if con_capturas else None
            (con_foto if uri else sin_foto).append((f, uri))
        partes = []
        if con_foto:
            tarjetas = []
            for f, uri in con_foto:
                desc = texto(f.get("texto"))
                tarjetas.append(
                    '<article class="feature">'
                    f'<figure class="shot-frame"><img src="{uri}" alt="{e(texto(f.get("alt")) or texto(f.get("titulo")))}"></figure>'
                    f'<div>{icono(f.get("icono") or "check")}<h3>{e(texto(f.get("titulo")))}</h3>'
                    + (f"<p>{e(desc)}</p>" if desc else "")
                    + "</div></article>"
                )
            partes.append(f'<div class="features">{"".join(tarjetas)}</div>')
        if sin_foto:
            filas = []
            for f, _ in sin_foto:
                desc = texto(f.get("texto"))
                filas.append(
                    f'<div class="feature-row">{icono(f.get("icono") or "check")}<div><h3>{e(texto(f.get("titulo")))}</h3>'
                    + (f"<p>{e(desc)}</p>" if desc else "")
                    + "</div></div>"
                )
            extra = '<div class="feature-list mt-32">' + "".join(filas) + "</div>" if con_foto else f'<div class="card"><div class="feature-list">{"".join(filas)}</div></div>'
            partes.append(extra)
        return "".join(partes)

    def bloque_pasos(self) -> str:
        pasos = [p for p in lista(self.com.get("como_funciona")) if isinstance(p, dict) and texto(p.get("titulo"))]
        if not pasos:
            return self.pendiente("El flujo de uso en tres pasos está pendiente de confirmar.")
        items = []
        for p in pasos[:4]:
            det = texto(p.get("texto"))
            items.append(f'<div class="step"><h3>{e(texto(p.get("titulo")))}</h3>' + (f"<p>{e(det)}</p>" if det else "") + "</div>")
        return f'<div class="steps">{"".join(items)}</div>'

    # ---------- ficha cliente ----------
    def ficha(self) -> str:
        nombre = self.req(self.app.get("nombre"), "app.nombre")
        tagline = self.req(self.app.get("tagline"), "app.tagline")
        version = texto(self.app.get("version"))
        plataforma = texto(self.app.get("plataforma"))
        categoria = texto(self.app.get("categoria"))
        primera = next(iter(self.capturas.values()), None)
        primera_uri = self.img_captura(primera.get("archivo")) if primera else None

        meta = []
        if version:
            meta.append(f'<span class="pill">Versión <strong>{e(version)}</strong></span>')
        if plataforma:
            meta.append(f'<span class="pill"><strong>{e(plataforma)}</strong></span>')
        if categoria:
            meta.append(f'<span class="pill">{e(categoria)}</span>')

        acciones = []
        if texto(self.apk.get("url")):
            acciones.append(
                f'<a class="btn btn-primario" href="{e(texto(self.apk.get("url")))}" download>{svg_icono_suelto("download")}<span>Descargar APK</span></a>'
            )
        if texto(self.pc.get("url")):
            acciones.append(
                f'<a class="btn btn-secundario" href="{e(texto(self.pc.get("url")))}" download>{svg_icono_suelto("download")}<span>Descargar para {e(texto(self.pc.get("etiqueta")) or "Windows")}</span></a>'
            )
        acciones.append('<a class="btn btn-secundario" href="#funciones">Ver funciones</a>')

        nota_hero = []
        if plataforma:
            nota_hero.append(plataforma)
        if texto(self.apk.get("tamano")):
            nota_hero.append(texto(self.apk.get("tamano")))
        if version:
            nota_hero.append(f"v{version}")
        if texto(self.apk.get("validado")):
            nota_hero.append(f"APK validado el {texto(self.apk.get('validado'))}")

        hero_media = ""
        if primera_uri:
            hero_media = (
                '<div class="hero-media"><figure class="shot-frame">'
                f'<img src="{primera_uri}" alt="{e(texto(primera.get("alt")) or texto(primera.get("titulo")) or ("Captura de " + nombre))}">'
                "</figure>"
                + (f'<p class="shot-caption">{e(texto(primera.get("titulo")))}</p>' if texto(primera.get("titulo")) else "")
                + "</div>"
            )

        toc = [
            ("resumen", "En resumen"),
            ("funciones", "Funciones clave"),
            ("como-funciona", "Cómo funciona"),
            ("precio", "Precio"),
            ("descarga", "Descarga y contacto"),
        ]
        p = []
        p.append(self.head(f"{nombre} · Ficha para clientes", f"{nombre}: {tagline}"))
        p.append("<body>")
        p.append('<a class="skip-link" href="#contenido">Saltar al contenido</a>')
        p.append(self.topbar(toc, "Ficha para clientes"))
        p.append('<main id="contenido">')
        p.append(
            '<section class="wrap hero" id="inicio" aria-labelledby="titulo-app">'
            "<div>"
            f'<p class="kicker">{e(" · ".join(x for x in [categoria or "Aplicación", plataforma] if x))}</p>'
            f'<h1 id="titulo-app">{e(nombre)}</h1>'
            f'<p class="lead">{e(tagline)}</p>'
            + (f'<div class="hero-meta">{"".join(meta)}</div>' if meta else "")
            + f'<div class="actions">{"".join(acciones)}</div>'
            + (f'<p class="hero-note">{e(" · ".join(nota_hero))}</p>' if nota_hero else "")
            + "</div>"
            + hero_media
            + "</section>"
        )

        # Resumen
        resumen = []
        if texto(self.com.get("propuesta_valor")):
            resumen.append(
                '<div class="statement"><p>' + e(texto(self.com.get("propuesta_valor"))) + "</p><small>Propuesta de valor</small></div>"
            )
        descripcion = texto(self.app.get("descripcion"))
        resumen.append(
            '<div class="grid-2 mt-32">'
            + "".join(
                f'<div class="card">{icono(ico)}<h3>{e(t)}</h3><p>{e(v if v else "Pendiente de confirmar con el equipo de producto.")}</p></div>'
                for t, v, ico in [
                    ("El problema", texto(self.com.get("problema")), "target"),
                    ("Para quién es", texto(self.com.get("publico")), "users"),
                ]
            )
            + "</div>"
        )
        if descripcion:
            resumen.append(f'<div class="prose mt-24"><p>{e(descripcion)}</p></div>')
        p.append(f'<section class="section" aria-labelledby="t-resumen"><div class="wrap">{self.seccion_head("01", "En resumen", "", "resumen").replace("<h2>", "<h2 id=\"t-resumen\">", 1)}{"".join(resumen)}</div></section>')

        # Funciones
        p.append(
            '<section class="section" aria-labelledby="t-funciones"><div class="wrap">'
            + self.seccion_head("02", "Funciones clave", "Lo que la app resuelve en el día a día, con capturas reales.", "funciones").replace("<h2>", '<h2 id="t-funciones">', 1)
            + self.bloque_funciones()
            + "</div></section>"
        )

        # Beneficios + como funciona
        beneficios = self.bloque_beneficios()
        p.append(
            '<section class="section" aria-labelledby="t-como"><div class="wrap">'
            + self.seccion_head("03", "Cómo funciona", "Tres pasos para pasar de la descarga al primer uso.", "como-funciona").replace("<h2>", '<h2 id="t-como">', 1)
            + self.bloque_pasos()
            + '<h2 class="mt-32" id="t-beneficios" style="font-size:1.35rem;letter-spacing:-0.02em;margin-bottom:18px;">Lo que gana tu equipo</h2>'
            + beneficios
            + "</div></section>"
        )

        # Precio
        p.append(
            '<section class="section" aria-labelledby="t-precio"><div class="wrap">'
            + self.seccion_head("04", "Precio y condiciones", "", "precio").replace("<h2>", '<h2 id="t-precio">', 1)
            + self.bloque_precio(interno=False)
            + "</div></section>"
        )

        # Descarga
        p.append(
            '<section class="section" aria-labelledby="t-descarga"><div class="wrap">'
            + self.seccion_head("05", "Descarga y contacto", "Instala la app desde el APK oficial o el ejecutable para Windows y habla con el equipo si necesitas ayuda." if texto(self.pc.get("url")) else "Instala la app desde el APK oficial y habla con el equipo si necesitas ayuda.", "descarga").replace("<h2>", '<h2 id="t-descarga">', 1)
            + self.bloque_descarga(interno=False)
            + "</div></section>"
        )
        p.append("</main>")
        p.append(self.footer())
        p.append("</body>\n</html>\n")
        return "\n".join(p)

    # ---------- kit comercial ----------
    def kit(self) -> str:
        nombre = self.req(self.app.get("nombre"), "app.nombre")
        tagline = self.req(self.app.get("tagline"), "app.tagline")
        com = self.com
        toc_items = [
            ("posicionamiento", "Posicionamiento"),
            ("publico", "Público y problema"),
            ("beneficios", "Propuesta de valor"),
            ("funciones", "Funciones clave"),
            ("guion", "Guion de demo"),
            ("precio", "Precio y oferta"),
            ("objeciones", "Objeciones"),
            ("textos", "Textos listos"),
            ("faq", "Preguntas frecuentes"),
            ("descarga", "Descarga y verificación"),
        ]
        toc = "".join(f'<a href="#{a}"><span>{i + 1:02d}</span>{e(t)}</a>' for i, (a, t) in enumerate(toc_items))

        p = []
        p.append(self.head(f"{nombre} · Kit comercial", f"Kit para vender {nombre}: posicionamiento, guion, objeciones y textos listos."))
        p.append("<body>")
        p.append('<a class="skip-link" href="#contenido">Saltar al contenido</a>')
        p.append(self.topbar([(a, t) for a, t in toc_items[:5]], "Kit comercial"))
        p.append('<main id="contenido">')

        acciones = []
        if texto(self.apk.get("url")):
            acciones.append(
                f'<a class="btn btn-primario" href="{e(texto(self.apk.get("url")))}" download>{svg_icono_suelto("download")}<span>Descargar APK</span></a>'
            )
        if texto(self.pc.get("url")):
            acciones.append(
                f'<a class="btn btn-secundario" href="{e(texto(self.pc.get("url")))}" download>{svg_icono_suelto("download")}<span>Descargar para {e(texto(self.pc.get("etiqueta")) or "Windows")}</span></a>'
            )
        acciones.append('<a class="btn btn-secundario" href="ficha-cliente.html">Abrir ficha de cliente</a>')
        meta = []
        if texto(self.app.get("version")):
            meta.append(f'<span class="pill">Versión <strong>{e(texto(self.app.get("version")))}</strong></span>')
        if texto(self.app.get("plataforma")):
            meta.append(f'<span class="pill"><strong>{e(texto(self.app.get("plataforma")))}</strong></span>')
        p.append(
            '<section class="wrap hero" id="inicio" style="padding-bottom:40px;">'
            "<div>"
            '<p class="kicker">Kit comercial · uso interno</p>'
            f'<h1>Vender {e(nombre)}</h1>'
            f'<p class="lead">{e(tagline)}. Argumentos, guion de demo, objeciones y textos listos para copiar.</p>'
            + (f'<div class="hero-meta">{"".join(meta)}</div>' if meta else "")
            + f'<div class="actions">{"".join(acciones)}</div>'
            + "</div>"
            + f'<nav class="card card-quiet" aria-label="Índice del kit"><h2 style="font-size:1rem;font-weight:600;letter-spacing:-0.01em;">Contenido</h2><div class="toc" style="grid-template-columns:1fr;">{toc}</div></nav>'
            + "</section>"
        )

        # 01 Posicionamiento
        pitch = texto(com.get("elevator_pitch"))
        pos = com.get("posicionamiento") if isinstance(com.get("posicionamiento"), dict) else {}
        pos_keys = [
            ("para", "Para"),
            ("que_es", "Es"),
            ("que_hace", "Hace"),
            ("a_diferencia_de", "A diferencia de"),
            ("prueba", "Prueba"),
        ]
        pos_html = "".join(
            f'<div class="pos-item"><dt>{e(etiqueta)}</dt><dd>{e(texto(pos.get(clave)) or "Pendiente de confirmar")}</dd></div>'
            for clave, etiqueta in pos_keys
        )
        propuesta = texto(com.get("propuesta_valor"))
        sec = ['<section class="section" aria-labelledby="t-pos"><div class="wrap">']
        sec.append(self.seccion_head("01", "Posicionamiento", "La frase que ordena todo el discurso comercial.", "posicionamiento").replace("<h2>", '<h2 id="t-pos">', 1))
        if pitch:
            sec.append(f'<p class="pitch">“{e(pitch)}”</p>')
        elif propuesta:
            sec.append(f'<p class="pitch">“{e(propuesta)}”</p>')
        else:
            sec.append(self.pendiente("El elevator pitch está pendiente de redactar con el equipo de producto."))
        sec.append(f'<dl class="pos-grid">{pos_html}</dl>')
        if propuesta and pitch:
            sec.append(f'<div class="statement mt-32"><p>{e(propuesta)}</p><small>Propuesta de valor</small></div>')
        sec.append("</div></section>")
        p.append("".join(sec))

        # 02 Publico y problema
        sec = ['<section class="section" aria-labelledby="t-pub"><div class="wrap">']
        sec.append(self.seccion_head("02", "Público y problema", "A quién le hablas y qué dolor reconoce antes de que se lo nombres.", "publico").replace("<h2>", '<h2 id="t-pub">', 1))
        sec.append(self.tarjetas_problema_publico(interno=True))
        dif = [d for d in lista(com.get("diferenciadores")) if isinstance(d, str) and d.strip()]
        if dif:
            sec.append('<div class="card mt-24">' + icono("layers") + "<h3>Qué lo hace distinto</h3><ul class=\"feature-list mt-24\" style=\"margin-top:14px;\">" + "".join(f'<li class="feature-row">{icono("check")}<div><p style="color:var(--tinta);margin:0;">{e(d)}</p></div></li>' for d in dif) + "</ul></div>")
        sec.append("</div></section>")
        p.append("".join(sec))

        # 03 Beneficios
        sec = ['<section class="section" aria-labelledby="t-ben"><div class="wrap">']
        sec.append(self.seccion_head("03", "Propuesta de valor", "Beneficios en palabras del cliente, no en características técnicas.", "beneficios").replace("<h2>", '<h2 id="t-ben">', 1))
        if propuesta:
            sec.append(f'<div class="statement" style="margin-bottom:28px;"><p>{e(propuesta)}</p></div>')
        sec.append(self.bloque_beneficios())
        sec.append("</div></section>")
        p.append("".join(sec))

        # 04 Funciones
        sec = ['<section class="section" aria-labelledby="t-fun"><div class="wrap">']
        sec.append(self.seccion_head("04", "Funciones clave", "Qué mostrar en pantalla y qué decir de cada función.", "funciones").replace("<h2>", '<h2 id="t-fun">', 1))
        sec.append(self.bloque_funciones())
        sec.append("</div></section>")
        p.append("".join(sec))

        # 05 Guion demo
        sec = ['<section class="section" aria-labelledby="t-guion"><div class="wrap">']
        sec.append(self.seccion_head("05", "Guion de demo", "Recorrido corto: una función por paso, con la frase que la explica.", "guion").replace("<h2>", '<h2 id="t-guion">', 1))
        pasos = [g for g in lista(com.get("guion_demo")) if isinstance(g, dict) and texto(g.get("paso"))]
        if pasos:
            filas = []
            for g in pasos:
                uri = self.img_captura(g.get("captura"))
                foto = f'<figure class="shot-frame"><img src="{uri}" alt="Captura del paso {e(texto(g.get("paso")))}"></figure>' if uri else ""
                filas.append(
                    '<div class="demo-step">'
                    f'<div><h3>{e(texto(g.get("paso")))}</h3><p>{e(texto(g.get("que_decir")))}</p></div>'
                    f"{foto}</div>"
                )
            sec.append(f'<div class="demo-script">{"".join(filas)}</div>')
        else:
            sec.append(self.pendiente("El guion de demo está pendiente. Mientras tanto, usa las funciones clave en el orden en que aparecen."))
        sec.append("</div></section>")
        p.append("".join(sec))

        # 06 Precio
        sec = ['<section class="section" aria-labelledby="t-pre"><div class="wrap">']
        sec.append(self.seccion_head("06", "Precio y oferta", "Cifras confirmadas por producto. Si no aparecen, no las improvises.", "precio").replace("<h2>", '<h2 id="t-pre">', 1))
        sec.append(self.bloque_precio(interno=True))
        sec.append("</div></section>")
        p.append("".join(sec))

        # 07 Objeciones
        sec = ['<section class="section" aria-labelledby="t-obj"><div class="wrap">']
        sec.append(self.seccion_head("07", "Objeciones", "Lo que frena la venta y una respuesta breve para cada caso.", "objeciones").replace("<h2>", '<h2 id="t-obj">', 1))
        objeciones = [o for o in lista(com.get("objeciones")) if isinstance(o, dict) and texto(o.get("objecion"))]
        if objeciones:
            sec.append('<div class="obj-list">' + "".join(f'<div class="obj"><h3><span aria-hidden="true">{i + 1:02d}</span>{e(texto(o.get("objecion")))}</h3><p>{e(texto(o.get("respuesta")) or "Pendiente de confirmar")}</p></div>' for i, o in enumerate(objeciones)) + "</div>")
        else:
            sec.append(self.pendiente("Las objeciones frecuentes están pendientes. Pídelas al equipo que atiende clientes."))
        sec.append("</div></section>")
        p.append("".join(sec))

        # 08 Textos listos
        sec = ['<section class="section" aria-labelledby="t-txt"><div class="wrap">']
        sec.append(self.seccion_head("08", "Textos listos", "Copiar, pegar y adaptar el nombre del cliente. Sin promesas que no estén en los datos.", "textos").replace("<h2>", '<h2 id="t-txt">', 1))
        textos = com.get("textos") if isinstance(com.get("textos"), dict) else {}
        bloques = []
        for clave, titulo, ico in [("whatsapp", "WhatsApp", "message"), ("email", "Email", "mail"), ("redes", "Redes sociales", "globe")]:
            valor = texto(textos.get(clave))
            if valor:
                bloques.append(f'<div class="copy-block">{icono(ico, "icon icon-tinta")}<h3>{e(titulo)}</h3><p>{e(valor)}</p></div>')
        if bloques:
            sec.append("".join(bloques))
        else:
            sec.append(self.pendiente("Los textos para WhatsApp, email y redes están pendientes de redactar."))
        sec.append("</div></section>")
        p.append("".join(sec))

        # 09 FAQ
        sec = ['<section class="section" aria-labelledby="t-faq"><div class="wrap">']
        sec.append(self.seccion_head("09", "Preguntas frecuentes", "Respuestas cortas para dudas repetidas.", "faq").replace("<h2>", '<h2 id="t-faq">', 1))
        faqs = [f for f in lista(com.get("preguntas_frecuentes")) if isinstance(f, dict) and texto(f.get("pregunta"))]
        if faqs:
            sec.append('<div class="faq">' + "".join(f'<details><summary>{e(texto(f.get("pregunta")))}</summary><p>{e(texto(f.get("respuesta")) or "Pendiente de confirmar")}</p></details>' for f in faqs) + "</div>")
        else:
            sec.append(self.pendiente("Las preguntas frecuentes están pendientes de redactar."))
        sec.append("</div></section>")
        p.append("".join(sec))

        # 10 Descarga y verificacion
        sec = ['<section class="section" aria-labelledby="t-desc"><div class="wrap">']
        sec.append(self.seccion_head("10", "Descarga y verificación", "Datos del APK y del ejecutable de Windows validados. El QR apunta directo al archivo, no a una tienda." if texto(self.pc.get("url")) else "Datos del APK validados. El QR apunta directo al archivo, no a una tienda.", "descarga").replace("<h2>", '<h2 id="t-desc">', 1))
        sec.append(self.bloque_descarga(interno=True))
        sec.append("</div></section>")
        p.append("".join(sec))

        p.append("</main>")
        p.append(self.footer())
        p.append("</body>\n</html>\n")
        return "\n".join(p)


def main() -> int:
    ap = argparse.ArgumentParser(description="Genera ficha-cliente.html y kit-comercial.html offline.")
    ap.add_argument("--datos", required=True, help="Ruta a datos.json")
    ap.add_argument("--capturas", default=None, help="Carpeta de capturas (por defecto: capturas/ junto a datos.json)")
    ap.add_argument("--qr", default=None, help="PNG del QR (por defecto: qr-apk.png junto a datos.json)")
    ap.add_argument("--salida", required=True, help="Carpeta de salida")
    ap.add_argument("--strict", action="store_true", help="Falla si falta un campo requerido")
    args = ap.parse_args()

    datos_path = Path(args.datos).resolve()
    datos = json.loads(datos_path.read_text(encoding="utf-8"))
    capturas_dir = Path(args.capturas).resolve() if args.capturas else datos_path.parent / "capturas"
    qr_path = Path(args.qr).resolve() if args.qr else datos_path.parent / "qr-apk.png"
    salida = Path(args.salida).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    val_dir = salida / "validacion"
    val_dir.mkdir(exist_ok=True)

    m = Manual(datos, capturas_dir, qr_path if qr_path.is_file() else None)
    m.validar()
    ficha = m.ficha()
    kit = m.kit()
    (salida / "ficha-cliente.html").write_text(ficha, encoding="utf-8")
    (salida / "kit-comercial.html").write_text(kit, encoding="utf-8")
    pendientes = {"requeridos": sorted(set(m.pendientes_requeridos)), "opcionales": sorted(set(m.pendientes_opcionales))}
    (val_dir / "pendientes.json").write_text(json.dumps(pendientes, ensure_ascii=False, indent=2), encoding="utf-8")

    resumen = {
        "ok": not pendientes["requeridos"],
        "archivos": {
            "ficha-cliente.html": len(ficha.encode("utf-8")),
            "kit-comercial.html": len(kit.encode("utf-8")),
        },
        "pendientes": pendientes,
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    if args.strict and pendientes["requeridos"]:
        print("Faltan campos requeridos: " + ", ".join(pendientes["requeridos"]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
