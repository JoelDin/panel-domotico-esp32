#!/usr/bin/env python3
"""Pasa o plano do panel ESP32 (esphome/packages/widgets/plano_*.yaml, xerado por gen_plano.py)
a www/plan.json para o panel web de Home Assistant (casa-panel.js), e copia as imaxes dos apliques.
Ademais reescribe o bloque XERADO do principio de www/casa-panel.js (paleta, luces, persianas, vistas
do plano e límites de consumo por defecto) desde esphome/palette.yaml, esphome/devices.yaml e o plano,
para que o panel web use exactamente os mesmos datos ca pantalla ESP32.

Uso: python3 home-assistant/panel-web/build_plan.py   (despois de cambiar o plano, a paleta ou os aparatos)
"""
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ESP = ROOT / "esphome"
sys.path.insert(0, str(ESP / "tools"))
import aparatos  # noqa: E402  (esphome/tools/aparatos.py)
import paleta  # noqa: E402  (esphome/tools/paleta.py)

PALETTE = paleta.load()
OUT = Path(__file__).resolve().parent / "www"
VIEWS = {
    "p1": "plano_piso1.yaml",
    "p2": "plano_piso2.yaml",
    "f0": "plano_fachada_0.yaml",
    "f1": "plano_fachada_1.yaml",
    "f2": "plano_fachada_2.yaml",
    "f3": "plano_fachada_3.yaml",
}
FONT_PX = {"f_small": 15, "f_body": 19, "f_title": 28, "f_big": 40, "f_icon": 28, "f_icon_s": 20, "f_icon_l": 48}


class Loader(yaml.SafeLoader):
    pass


# Etiquetas de ESPHome (!lambda, !secret…): gárdase só o texto
Loader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else None)


def icon_names():
    """Código MDI → nome, dos comentarios de fonts.yaml ("\\U000F06A1" # home-outline)."""
    names = {}
    for m in re.finditer(r'"\\U000([0-9A-F]{5})"\s*#\s*([a-z0-9-]+)', (ESP / "packages/fonts.yaml").read_text()):
        names[chr(int(m.group(1), 16))] = m.group(2)
    return names


ICONS = icon_names()


def color(v):
    """0xRRGGBB (entero) o $c_nombre de la paleta (esphome/palette.yaml) → '#RRGGBB'."""
    if v is None:
        return None
    if isinstance(v, str) and v.startswith("$"):
        v = PALETTE[v[1:]]
    return "#%06X" % int(v)


def opa(v):
    if v is None:
        return None
    if v == "COVER":
        return 1
    if v == "TRANSP":
        return 0
    if isinstance(v, str) and v.endswith("%"):
        return int(v[:-1]) / 100
    return float(v)


def style(d):
    s = {}
    for k, out, f in (("bg_color", "bg", color), ("bg_opa", "bo", opa), ("border_color", "bc", color),
                      ("border_width", "bw", int), ("line_color", "lc", color), ("text_color", "tc", color),
                      ("opa", "o", opa), ("radius", "r", int)):
        if d.get(k) is not None:
            s[out] = f(d[k])
    return s


def size(v):
    if isinstance(v, str) and v.endswith("%"):
        return v
    return None if v is None else int(v)


def node(kind, d):
    n = {"t": kind}
    for k in ("id", "x", "y", "align"):
        if d.get(k) is not None:
            n[k] = d[k]
    for k, out in (("width", "w"), ("height", "h")):
        if d.get(k) is not None:
            n[out] = size(d[k])
    n.update(style(d))
    if d.get("border_side"):
        n["bs"] = d["border_side"]
    if d.get("hidden"):
        n["hidden"] = True
    if isinstance(d.get("checked"), dict):
        n["chk"] = style(d["checked"])
    if kind == "label":
        txt = str(d.get("text", ""))
        if len(txt) == 1 and txt in ICONS:
            n["icon"] = ICONS[txt]
        else:
            n["text"] = txt
        n["fs"] = FONT_PX.get(d.get("text_font"), 15)
    if kind == "line":
        n["pts"] = [[p["x"], p["y"]] for p in d["points"]]
        n["lw"] = int(d.get("line_width", 1))
    if kind == "image":
        n["src"] = str(d["src"]).removeprefix("gimg_") + ".png"
    for a in d.get("on_click") or []:
        if "homeassistant.action" in a:
            n["light"] = a["homeassistant.action"]["data"]["entity_id"]
        elif "script.execute" in a and isinstance(a["script.execute"], dict):
            n["cover"] = a["script.execute"]["i"]
    kids = [conv(w) for w in d.get("widgets") or []]
    if kids:
        n["kids"] = kids
    return n


def conv(w):
    (kind, d), = w.items()
    return node(kind, d or {})


def bindings():
    """Do script plan_register: que elementos marca cada luz e cada persiana."""
    lights, covers = {}, {}
    txt = (ESP / "packages/plano_gen.yaml").read_text()
    for i, o in re.findall(r"light_objs\[(\d+)\]\.push_back\(panel::obj_of\(id\((\w+)\)\)\)", txt):
        lights.setdefault(o, []).append(int(i))
    pat = r"cover_views\[(\d+)\]\.push_back\(\{panel::obj_of\(id\((\w+)\)\), panel::obj_of\(id\((\w+)\)\), (nullptr|panel::obj_of\(id\((\w+)\)\)), (nullptr|panel::obj_of\(id\((\w+)\)\)), (\d+), \"([^\"]*)\"\}\)"
    for m in re.finditer(pat, txt):
        covers.setdefault(int(m.group(1)), []).append(
            {"chip": m.group(2), "label": m.group(3), "bar": m.group(5), "blind": m.group(7),
             "bh": int(m.group(8)), "prefix": m.group(9)})
    return lights, covers


JS = OUT / "casa-panel.js"
GEN_START = "// >>> XERADO por build_plan.py"
GEN_END = "// <<< XERADO"


def js_config():
    """Bloque de constantes do panel web, cos mesmos datos ca pantalla ESP32."""
    subs, pkgs = aparatos.load()
    lights = sorted(((int(v["idx"]), v) for _, f, v in pkgs if f == "light.yaml"), key=lambda t: t[0])
    covers = sorted(((int(v["idx"]), v) for _, f, v in pkgs if f.startswith("cover")), key=lambda t: t[0])
    views = [[] for _ in range(6)]
    for v, c in re.findall(r"view_covers\[(\d)\]\.push_back\((\d+)\)", (ESP / "packages/plano_gen.yaml").read_text()):
        views[int(v)].append(int(c))
    fac = {k: [""] * 4 for k in ("NAME", "DIR", "SHORT")}
    for k, i, v in re.findall(r'panel::FAC_(NAME|DIR|SHORT)\[(\d)\] = "([^"]*)"', (ESP / "packages/plano_gen.yaml").read_text()):
        fac[k][int(i)] = v
    main_yaml = (ESP / "panel-8048s070.yaml").read_text()
    pw = {k: int(re.search(rf'^  {k}: "(\d+)"', main_yaml, re.M).group(1)) for k in ("consumo_maximo_w", "consumo_aviso_w")}
    j = lambda x: json.dumps(x, ensure_ascii=False)  # noqa: E731
    lines = [
        f"{GEN_START} desde esphome/palette.yaml, esphome/devices.yaml e o plano: non editar a man",
        "// Paleta (C.amber = \"#F5B841\"…)",
        "const C = " + j({k[2:]: "#%06X" % v for k, v in paleta.load().items()}) + ";",
        "// Luces: entidade por índice, índice por id (L.entrada) e se contan como interiores no resumo do plano",
        "const LIGHTS = " + j([v["entity"] for _, v in lights]) + ";",
        "const L = " + j({v["id"]: i for i, v in lights}) + ";",
        "const LIGHT_INTERIOR = " + j([v["interior"] == "true" for _, v in lights]) + ";",
        "// Persianas: [entidade, nome, piso] por índice, índice por id (CV.dorm), orientación e luces que se ven pola ventá",
        "const COVERS = " + j([[v["entity"], v["name"], v["floor"]] for _, v in covers]) + ";",
        "const CV = " + j({v["id"]: i for i, v in covers}) + ";",
        "const COVER_FACING = " + j([int(v["facing"]) for _, v in covers]) + ";",
        "const COVER_LIGHT = " + j([[int(x) for x in (v["light"], v["light2"]) if int(x) >= 0] for _, v in covers]) + ";",
        "// Persianas de cada vista do plano (0 piso 1, 1 piso 2, 2–5 fachadas)",
        "const VIEW_COVERS = " + j(views) + ";",
        "// Fachadas en el orden en que gira ▶: nombre, orientación y nombre corto (de FACADES en gen_plano.py)",
        "const FAC_NAME = " + j(fac["NAME"]) + ", FAC_DIR = " + j(fac["DIR"]) + ", FAC_SHORT = " + j(fac["SHORT"]) + ";",
        "// Límites de consumo por defecto (W), se HA non ten input_number.consumo_maximo / consumo_aviso",
        f"const PW_MAX_W = {pw['consumo_maximo_w']}, PW_ALARM_W = {pw['consumo_aviso_w']};",
        GEN_END,
    ]
    return "\n".join(lines)


def write_js_config():
    s = JS.read_text()
    a, b = s.index(GEN_START), s.index(GEN_END) + len(GEN_END)
    new = s[:a] + js_config() + s[b:]
    if new != s:
        JS.write_text(new)
        print("casa-panel.js: bloque xerado actualizado")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    views = {}
    for key, f in VIEWS.items():
        data = yaml.load((ESP / "packages/widgets" / f).read_text(), Loader=Loader)
        views[key] = [conv(w) for w in data]
    lights, covers = bindings()
    (OUT / "plan.json").write_text(json.dumps({"views": views, "lights": lights, "covers": covers},
                                              ensure_ascii=False, separators=(",", ":")))
    (OUT / "plano").mkdir(exist_ok=True)
    for png in (ESP / "images/plano").glob("*.png"):
        shutil.copy(png, OUT / "plano" / png.name)
    print("plan.json:", (OUT / "plan.json").stat().st_size, "bytes;", sum(len(v) for v in views.values()), "elementos")
    write_js_config()


if __name__ == "__main__":
    main()
