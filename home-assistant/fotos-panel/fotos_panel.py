#!/usr/bin/env python3
"""Fotos da pestana "Fotos" do panel.

Corre dentro do contedor de Home Assistant (ten Pillow), lanzado cada minuto polo timer
fotos-panel.timer da Pi:
  1. Le as fotos de /config/fotos_panel (a carpeta "Fotos panel" de Multimedia en HA: alí se soben).
  2. Por cada foto dorm ou cambiada fai unha copia do tamaño da pantalla (700x420, en QOI: sen perdas e moito máis rápido de descomprimir no ESP32 ca JPEG;
     endereitada segundo o EXIF e con bandas escuras se non encaixa) en /config/www/fotos_panel/.
     Fai tamén unha copia JPG (ata 1600 px) para o panel web de HA, que non le QOI.
     Borra as copias das fotos que xa non estean.
  3. Publica sensor.fotos_panel: estado = número de fotos; atributos url (base) e fotos
     ("nome1.qoi|nome2.qoi", por orde de nome), fotos_web (os JPG) e titulos (nomes dos ficheiros sen extensión).
Uso: HA_TOKEN=... python3 fotos_panel.py
"""
import hashlib
import json
import os
import socket
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

SRC = Path("/config/fotos_panel")
OUT = Path("/config/www/fotos_panel")
W, H = 700, 420
BG = (0x0E, 0x11, 0x16)
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".gif"}

try:   # fotos do móbil (HEIC), se está a librería
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("1.1.1.1", 80))   # no envía nada: solo para saber la IP local
        return s.getsockname()[0]
    finally:
        s.close()


def convert(src: Path, dst: Path):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((W, H), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), BG)
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    canvas.save(dst, "QOI")


def convert_web(src: Path, dst: Path):
    """Copia JPG para o panel web de HA (o navegador non le QOI): ata 1600 px, sen bordos."""
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((1600, 1600), Image.LANCZOS)
    im.save(dst, "JPEG", quality=85, optimize=True, progressive=True)


def main():
    SRC.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    fotos, web, titulos, keep = [], [], [], set()
    for f in sorted(SRC.iterdir(), key=lambda p: p.name.lower()):
        if not f.is_file() or f.suffix.lower() not in EXTS or f.name.startswith("."):
            continue
        st = f.stat()
        h = hashlib.sha1(f"{f.name}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()[:12]
        dst = OUT / f"{h}.qoi"
        dst_web = OUT / f"{h}.jpg"
        try:
            if not dst.exists():
                convert(f, dst)
            if not dst_web.exists():
                convert_web(f, dst_web)
        except Exception as e:
            print(f"Non se puido converter {f.name}: {e}")
            continue
        keep.update({dst.name, dst_web.name})
        fotos.append(dst.name)
        web.append(dst_web.name)
        titulos.append(f.stem.replace("_", " "))
    for old in list(OUT.glob("*.jpg")) + list(OUT.glob("*.qoi")):
        if old.name not in keep:
            old.unlink()
    state = {
        "state": str(len(fotos)),
        "attributes": {
            "friendly_name": "Fotos do panel",
            "icon": "mdi:image-multiple",
            "url": f"http://{lan_ip()}:8123/local/fotos_panel/",
            "fotos": "f:" + "|".join(fotos),
            "fotos_web": "w:" + "|".join(web),
            "titulos": "t:" + "|".join(titulos),
        },
    }
    req = urllib.request.Request(
        "http://127.0.0.1:8123/api/states/sensor.fotos_panel", data=json.dumps(state).encode(),
        headers={"Authorization": "Bearer " + os.environ["HA_TOKEN"], "Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10).read()


if __name__ == "__main__":
    main()
