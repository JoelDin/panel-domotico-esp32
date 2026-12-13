#!/usr/bin/env python3
"""Genera la página Plano del panel: piso 1, piso 2 y las cuatro fachadas, con luces y persianas en su sitio real.

Salidas (en esphome/packages/):
  widgets/plano_piso1.yaml, widgets/plano_piso2.yaml    plantas
  widgets/plano_fachada_0..3.yaml                       fachadas: 0 principal, 1 lateral, 2 traseira, 3 lateral
  plano_gen.yaml   script plan_register: enlaza cada luz y persiana con sus elementos (panel_helpers.h)

Con --preview DIR dibuja además una vista previa PNG de cada vista (800x480, como la pantalla).
Siempre comprueba que ningún texto o botón se solape con otro, con una línea o con una ventana.

Los datos de la casa (plantas y fachadas) están en FLOORS y FACADES, más abajo. Los de este repositorio
son de una casa de ejemplo inventada: cámbialos por los de tu vivienda (ver README → «Adaptarlo a tu casa»).

Uso:  python3 tools/gen_plano.py [--preview DIR]   (la vista previa y la medida de textos usan Pillow)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "packages"

# ── Zona de la pantalla donde va el plano (a la derecha de la columna de botones) ──
BOX_X, BOX_Y, BOX_W, BOX_H = 186, 6, 606, 468
S = 55            # píxeles por metro (plantas)
GAP = 6           # grosor de pared entre salas (px)
BAR = 8           # grosor de la ventana dibujada sobre la pared
CHIP_W, CHIP_H = 60, 26
# Botones ◀ ▶ de las fachadas (los pone lvgl-ui.yaml; aquí solo para comprobar solapes)
FAC_NAV = [(192, 10, 104, 38), (682, 10, 104, 38)]

# Colores (los de la paleta del panel)
C_WALL = 0x2B3340
C_ROOM = 0x1A2029
C_ROOM_ON = 0x3D2E0F
C_LABEL = 0xC9CED6
C_FIX = 0x4A5260
C_ON = 0xF5B841
C_STAIRS = 0x343D4A
C_LINE = 0x8A93A0
C_GLASS = 0x2B5070
C_GLASS_ON = 0xE2B95A
C_GLASS_DARK = 0x1D2733
C_FRAME = 0xB8BEC7
C_BLIND = 0x6B7686
C_CHIP = 0x1F4E6E     # solo para la vista previa y la comprobación de solapes

# Luces (índice en panel::light_objs): entidad de HA
LIGHTS = {0: "light.luz_sala_cocina", 1: "light.luz_pasillo_habitacion", 2: "light.luz_mesa_despacho",
          3: "light.luces_exterior"}
# Persianas: id → índice en panel::COVERS (mismo orden que en panel_helpers.h)
COVER_IDX = {"sala": 0, "estor": 1, "cocina": 2, "despacho": 3, "dorm": 4, "pasillo": 5, "bano_blanco": 6,
             "principal": 7, "hab1": 8, "hab2": 9, "bano_arriba": 10}

# ════════════════════════════════════════════════════════════════════════════════════════════════
#  CASA DE EJEMPLO (inventada). Para adaptar el panel a otra vivienda, cambia FLOORS y FACADES.
#  Orientación del ejemplo: fachada principal al sur (180°), trasera al norte (0°),
#  pared x = 0 al oeste (270°) y pared x = W al este (90°).
# ════════════════════════════════════════════════════════════════════════════════════════════════

# ── Plantas ──
# Coordenadas en metros: x = desde la pared x = 0 hasta la x = W; y = desde la pared trasera (y = 0) hasta
# la fachada principal (y = D). En pantalla: la trasera a la izquierda, la principal a la derecha y x = 0 abajo.
# room: (id, nombre o None, [rectángulos (x0, x1, y0, y1)], luz o None, posición del nombre (x, y))
#   Los rectángulos de una misma sala se solapan para que no quede pared entre ellos.
# door: (x0, x1, y0, y1, luz o None): hueco de puerta; cubre la pared entre dos salas (o la exterior)
# wall: ((x, y), (x, y)): tabique suelto dentro de una sala
# window: (persiana o None, pared, desde, hasta, botón: "in" = junto a la ventana, o ((x, y), ancho, alto))
#   pared: ("x", valor) = pared a lo largo de y en x=valor; ("y", valor) = pared a lo largo de x en y=valor
# fixture: (luz, "line", (x0, y0), (x1, y1)) o (luz, "dot", (x, y))
# exterior: (pared x, y): luz exterior en la pared x = 0 o x = W
FLOORS = {
    1: dict(
        W=8.0, D=10.5,
        rooms=[
            ("bano", "Baño", [(0, 3.4, 0, 2.6)], None, (1.9, 1.3)),
            ("dorm", "Dormitorio", [(0, 3.4, 2.7, 6.2)], None, (1.9, 4.45)),
            ("estudo", "Estudo", [(0, 3.4, 6.3, 10.5)], 2, (1.9, 8.0)),
            ("pasillo", None, [(3.5, 4.5, 0, 6.2)], 1, None),
            ("escaleira", None, [(4.6, 8.0, 0, 1.9)], None, None),
            # Cociña, salón y entrada: una sola sala
            ("sala", None, [(4.6, 8.0, 2.0, 10.5), (3.5, 4.6, 6.3, 10.5)], 0, None),
        ],
        labels=[("Pasillo", (4.0, 3.9)), ("Cociña", (6.3, 3.6)), ("Salón", (6.3, 8.6)), ("Entrada", (4.0, 9.0))],
        walls=[],
        doors=[
            (3.33, 3.57, 0.8, 1.7, 1),       # pasillo → baño
            (3.33, 3.57, 3.6, 4.5, 1),       # pasillo → dormitorio
            (4.43, 4.67, 0.4, 1.5, 1),       # pasillo → escaleira
            (4.43, 4.67, 2.6, 3.5, 1),       # pasillo → cociña
            (3.6, 4.4, 6.13, 6.37, 0),       # pasillo → entrada
            (3.33, 3.57, 7.0, 7.9, 0),       # entrada → estudo
            (3.6, 4.4, 10.42, 10.6, 0),      # porta da rúa
        ],
        windows=[
            ("pasillo", ("y", 0), 3.55, 4.45, ((4.0, 1.3), 50, 22)),     # botón dentro (pasillo estreito)
            ("bano_blanco", ("x", 0), 0.6, 1.8, "in"),
            ("dorm", ("x", 0), 3.6, 5.0, "in"),
            ("despacho", ("x", 0), 7.6, 9.0, "in"),
            ("cocina", ("x", 8.0), 3.2, 4.6, "in"),
            ("sala", ("x", 8.0), 7.2, 8.6, "in"),
            ("estor", ("y", 10.5), 4.9, 7.7, "in"),
            (None, ("y", 10.5), 1.0, 2.4, None),       # ventá do estudo á fachada (sen persiana)
        ],
        fixtures=[
            (0, "line", (4.85, 6.1), (7.75, 6.1)),         # luz salón·cociña: tira de lado a lado
            (1, "dot", (4.0, 5.0)),                        # plafón do pasillo
            (2, "line", (2.9, 8.9), (2.9, 10.2)),          # luz da mesa do estudo
        ],
        exterior=[(0, 6.25), (8.0, 9.6)],
        stairs=(4.6, 8.0, 0, 1.9),
    ),
    2: dict(
        W=8.0, D=10.5,
        rooms=[
            ("principal", "Hab. principal", [(0, 3.4, 0, 4.6)], None, (1.7, 2.6)),
            ("hab1", "Hab. 1", [(0, 3.4, 4.7, 10.5)], None, (1.7, 7.6)),
            ("hall", None, [(3.5, 4.5, 0, 10.5)], None, None),
            ("escaleira", None, [(4.6, 8.0, 0, 1.9)], None, None),
            ("bano_arriba", "Baño", [(4.6, 8.0, 2.0, 4.6)], None, (6.3, 3.0)),
            ("hab2", "Hab. 2", [(4.6, 8.0, 4.7, 10.5)], None, (6.3, 7.6)),
        ],
        labels=[],
        walls=[],
        doors=[
            (3.33, 3.57, 2.6, 3.5, None),    # hall → hab. principal
            (3.33, 3.57, 6.0, 6.9, None),    # hall → hab. 1
            (4.43, 4.67, 0.3, 1.6, None),    # hall → escaleira
            (4.43, 4.67, 2.6, 3.5, None),    # hall → baño
            (4.43, 4.67, 6.0, 6.9, None),    # hall → hab. 2
        ],
        windows=[
            ("principal", ("y", 0), 1.0, 2.4, "in"),
            ("bano_arriba", ("x", 8.0), 2.6, 3.9, "in"),
            ("hab1", ("y", 10.5), 1.0, 2.4, "in"),
            ("hab2", ("y", 10.5), 5.6, 7.0, "in"),
        ],
        fixtures=[],
        exterior=[(0, 6.25), (8.0, 9.6)],
        stairs=(4.6, 8.0, 0, 1.9),
    ),
}

# ── Fachadas ──
# Coordenadas libres (aquí 100 unidades = 1 m): la escala la ajusta el generador.
# Suelo en 800, piso 1 de 800 a 520, piso 2 de 520 a 240 y tejado encima.
# fills: rectángulos rellenos; lines: polilíneas gruesas; thin: finas; doors: (x0, y0, x1, y1)
# window: (persiana o None, luz o None, (x0, y0, x1, y1), nombre del botón o None, "dark" = sin luz)
# ext: (x, y) de cada luz exterior que se ve en esa fachada
_ROOF_GABLE = [(60, 240), (500, 40), (940, 240), (60, 240)]
FACADES = [
    dict(  # 0 · Principal (sur, 180°): a la izquierda la pared x = 0
        name="Principal", dir="sur", bbox=(40, 40, 960, 802), fit="box",
        fills=[((100, 240, 900, 800), 0x161B22)],
        lines=[_ROOF_GABLE, [(100, 240), (100, 800)], [(900, 240), (900, 800)], [(40, 800), (960, 800)]],
        thin=[[(100, 520), (900, 520)]],
        doors=[(460, 600, 540, 800)],
        windows=[(None, 2, (200, 570, 340, 690), None, None),
                 ("estor", 0, (590, 560, 870, 700), "Ventanal", None),
                 ("hab1", None, (200, 300, 340, 420), "Hab. 1", None),
                 ("hab2", None, (660, 300, 800, 420), "Hab. 2", None)],
        ext=[],
    ),
    dict(  # 1 · Lateral este (90°): a la izquierda la fachada principal
        name="Lateral", dir="leste", bbox=(60, 110, 1190, 802), fit="width",
        fills=[((100, 240, 1150, 800), 0x161B22)],
        lines=[[(60, 240), (100, 120), (1150, 120), (1190, 240), (60, 240)],
               [(100, 240), (100, 800)], [(1150, 240), (1150, 800)], [(60, 800), (1190, 800)]],
        thin=[[(100, 520), (1150, 520)]],
        doors=[],
        windows=[("sala", 0, (290, 580, 430, 690), "Salón", None),
                 ("cocina", 0, (690, 580, 830, 690), "Cociña", None),
                 ("bano_arriba", None, (760, 310, 890, 410), "Baño", None),
                 (None, None, (300, 310, 420, 410), None, "dark")],
        ext=[(170, 560)],
    ),
    dict(  # 2 · Traseira (norte, 0°): a la izquierda la pared x = W
        name="Traseira", dir="norte", bbox=(40, 40, 960, 802), fit="box",
        fills=[((100, 240, 900, 800), 0x161B22)],
        lines=[_ROOF_GABLE, [(100, 240), (100, 800)], [(900, 240), (900, 800)], [(40, 800), (960, 800)]],
        thin=[[(100, 520), (900, 520)]],
        doors=[],
        windows=[("pasillo", 1, (455, 580, 545, 690), "Pasillo", None),
                 (None, None, (220, 600, 320, 680), None, "dark"),
                 ("principal", None, (660, 300, 800, 420), "Principal", None)],
        ext=[],
    ),
    dict(  # 3 · Lateral oeste (270°): a la izquierda la trasera
        name="Lateral", dir="oeste", bbox=(60, 110, 1190, 802), fit="width",
        fills=[((100, 240, 1150, 800), 0x161B22)],
        lines=[[(60, 240), (100, 120), (1150, 120), (1190, 240), (60, 240)],
               [(100, 240), (100, 800)], [(1150, 240), (1150, 800)], [(60, 800), (1190, 800)]],
        thin=[[(100, 520), (1150, 520)]],
        doors=[],
        windows=[("bano_blanco", None, (160, 590, 280, 680), "Baño", None),
                 ("dorm", None, (460, 580, 600, 690), "Dormitorio", None),
                 ("despacho", 2, (860, 580, 1000, 690), "Estudo", None),
                 (None, None, (160, 310, 280, 410), None, "dark"),
                 (None, None, (860, 310, 980, 410), None, "dark")],
        ext=[(725, 560)],
    ),
]


class Out:
    """Acumula los elementos de una vista: YAML (relativo al contenedor) y figuras para la vista previa."""

    def __init__(self):
        self.yaml = ["# GENERADO por tools/gen_plano.py — no editar a mano\n"]
        self.shapes = []      # (tipo, datos) en coordenadas absolutas de pantalla
        self.obstacles = []   # rectángulos y segmentos que ningún texto o botón debe pisar

    def obj(self, x, y, w, h, color, radius=0, oid=None, kind="obj", extra="", border=None, preview=None,
            obstacle=False):
        x, y, w, h = round(x), round(y), round(w), round(h)
        s = f"- {kind}:\n"
        if oid:
            s += f"    id: {oid}\n"
        s += (f"    x: {x - BOX_X}\n    y: {y - BOX_Y}\n    width: {w}\n    height: {h}\n"
              f"    bg_color: 0x{color:06X}\n    bg_opa: COVER\n    radius: {radius}\n"
              f"    shadow_width: 0\n    outline_width: 0\n    pad_all: 0\n    scrollable: false\n")
        if border:
            s += f"    border_width: {border[0]}\n    border_color: 0x{border[1]:06X}\n"
        else:
            s += "    border_width: 0\n"
        if kind == "obj":
            s += "    clickable: false\n"
        s += extra
        self.yaml.append(s)
        self.shapes.append(("rect", (x, y, w, h), preview if preview is not None else color, radius, border))
        if obstacle:
            self.obstacles.append(("rect", (x, y, w, h)))

    def line(self, pts, width, color, oid=None, on_color=None, obstacle=True):
        pts = [(round(a), round(b)) for a, b in pts]
        p = ", ".join(f"{{x: {a - BOX_X}, y: {b - BOX_Y}}}" for a, b in pts)
        s = "- line:\n"
        if oid:
            s += f"    id: {oid}\n"
        s += f"    points: [{p}]\n    line_width: {width}\n    line_color: 0x{color:06X}\n    line_rounded: true\n"
        if on_color is not None:
            s += f"    checked:\n      line_color: 0x{on_color:06X}\n"
        self.yaml.append(s)
        self.shapes.append(("line", pts, width, on_color if on_color is not None and PREVIEW_ON else color))
        if obstacle:
            for a, b in zip(pts, pts[1:]):
                self.obstacles.append(("seg", (a, b, width)))

    def label(self, text, cx, cy, font="f_small", color=C_LABEL, oid=None):
        w, h = text_size(text, font)
        x, y = round(cx - w / 2), round(cy - h / 2)
        s = "- label:\n"
        if oid:
            s += f"    id: {oid}\n"
        s += f"    text: \"{text}\"\n    x: {x - BOX_X}\n    y: {y - BOX_Y}\n    text_font: {font}\n    text_color: 0x{color:06X}\n"
        self.yaml.append(s)
        self.shapes.append(("text", (x, y, w, h), text, font, color))

    def chip(self, cover, cx, cy, text, width=CHIP_W, height=CHIP_H, facade=False):
        x, y = round(cx - width / 2), round(cy - height / 2)
        cid, lid = (f"pfc_{cover}", f"pfl_{cover}") if facade else (f"pwc_{cover}", f"pwl_{cover}")
        self.yaml.append(
            f"- button:\n    id: {cid}\n    x: {x - BOX_X}\n    y: {y - BOX_Y}\n    width: {width}\n    height: {height}\n"
            f"    bg_color: 0x262E3A\n    bg_opa: COVER\n    radius: {height // 2}\n    border_width: 0\n"
            f"    shadow_width: 0\n    outline_width: 0\n    pad_all: 0\n"
            f"    pressed:\n      bg_color: 0x3A4555\n"
            f"    widgets:\n      - label:\n          id: {lid}\n          text: \"{text}\"\n          align: CENTER\n"
            f"          text_font: f_small\n          text_color: 0xFFFFFF\n"
            f"    on_click:\n      - script.execute:\n          id: open_cover\n          i: {COVER_IDX[cover]}\n")
        self.shapes.append(("rect", (x, y, width, height), C_CHIP, height // 2, None))
        w, h = text_size(text, "f_small")
        self.shapes.append(("text", (round(cx - w / 2), round(cy - h / 2), w, h), text, "f_small", 0xFFFFFF))
        return (x, y, width, height)


# ── Medida de textos (con la misma fuente Inter que usa el panel) ──
FONTS = {"f_small": ("Inter@500@False@v1.ttf", 15), "f_body": ("Inter@600@False@v1.ttf", 19)}
_font_cache = {}
PREVIEW_ON = False


def font(name):
    if name not in _font_cache:
        try:
            from PIL import ImageFont
            f, size = FONTS[name]
            _font_cache[name] = ImageFont.truetype(str(ROOT / ".esphome/font" / f), size)
        except Exception:
            _font_cache[name] = None
    return _font_cache[name]


def text_size(text, fname):
    f = font(fname)
    if f is None:   # sin Pillow o sin la fuente: estimación
        return round(len(text) * FONTS[fname][1] * 0.55), round(FONTS[fname][1] * 1.2)
    l, t, r, b = f.getbbox(text)
    return r, round(FONTS[fname][1] * 1.2)


def lit():
    """Estilo de un elemento que se pone en ámbar con su luz (estado CHECKED)."""
    return f"    checked:\n      bg_color: 0x{C_ON:06X}\n"


# ── Plantas ──
def floor_view(n):
    f = FLOORS[n]
    W, D = f["W"], f["D"]
    ox = BOX_X + (BOX_W - D * S) / 2
    oy = BOX_Y + (BOX_H - W * S) / 2

    def P(x, y):   # metros → pantalla
        return ox + y * S, oy + (W - x) * S

    def R(x0, x1, y0, y1):   # rectángulo en metros → (x, y, w, h) en pantalla
        (sx0, sy1), (sx1, sy0) = P(x0, y0), P(x1, y1)
        return sx0, sy0, sx1 - sx0, sy1 - sy0

    o = Out()
    reg_lights = {}
    # Losa = paredes exteriores e interiores (las salas se dibujan encima, separadas por GAP)
    o.obj(ox - GAP, oy - GAP, D * S + 2 * GAP, W * S + 2 * GAP, C_WALL, radius=10)
    for rid, name, rects, light, lpos in f["rooms"]:
        for k, (x0, x1, y0, y1) in enumerate(rects):
            sx, sy, sw, sh = R(x0, x1, y0, y1)
            x, y, w, h = sx + GAP / 2, sy + GAP / 2, sw - GAP, sh - GAP
            oid = f"plr{n}_{rid}" + (f"_{k}" if len(rects) > 1 else "")
            if light is None:
                o.obj(x, y, w, h, C_ROOM, radius=6, oid=oid)
            else:
                o.obj(x, y, w, h, C_ROOM, radius=6, oid=oid, kind="button",
                      preview=C_ROOM_ON if PREVIEW_ON else C_ROOM, extra=(
                          f"    pressed:\n      bg_color: 0x222A35\n    checked:\n      bg_color: 0x{C_ROOM_ON:06X}\n"
                          f"    on_click:\n      - homeassistant.action:\n          action: light.toggle\n"
                          f"          data:\n            entity_id: {LIGHTS[light]}\n"))
                reg_lights.setdefault(light, []).append(oid)
    # Huecos de puerta: tapan la pared entre dos salas con el color de la sala
    for k, (x0, x1, y0, y1, light) in enumerate(f["doors"]):
        oid = f"pld{n}_{k}" if light is not None else None
        o.obj(*R(x0, x1, y0, y1), C_ROOM, oid=oid,
              preview=C_ROOM_ON if (PREVIEW_ON and light is not None) else C_ROOM,
              extra=f"    checked:\n      bg_color: 0x{C_ROOM_ON:06X}\n" if light is not None else "")
        if light is not None:
            reg_lights.setdefault(light, []).append(oid)
    # Tabiques sueltos
    for a, b in f["walls"]:
        o.line([P(*a), P(*b)], GAP, C_WALL)
    # Escalera: peldaños a lo largo de x (horizontales en pantalla) y separación de los dos tramos
    x0, x1, y0, y1 = f["stairs"]
    ym = (y0 + y1) / 2
    steps = 9
    for k in range(1, steps):
        xx = x0 + (x1 - x0) * k / steps
        o.line([P(xx, y0 + 0.12), P(xx, ym - 0.06)], 2, C_STAIRS)
        o.line([P(xx, ym + 0.06), P(xx, y1 - 0.12)], 2, C_STAIRS)
    o.line([P(x0 + 0.12, ym), P(x1 - 0.12, ym)], 3, C_STAIRS)
    # Luces en su sitio real
    for light, kind, *pts in f["fixtures"]:
        oid = f"plf_{light}_{n}"
        if kind == "line":
            o.line([P(*pts[0]), P(*pts[1])], 6, C_FIX, oid=oid, on_color=C_ON)
        else:
            cx, cy = P(*pts[0])
            o.obj(cx - 8, cy - 8, 16, 16, C_FIX, radius=8, oid=oid, extra=lit(),
                  preview=C_ON if PREVIEW_ON else C_FIX, obstacle=True)
        reg_lights.setdefault(light, []).append(oid)
    # Luces exteriores, por fuera de la pared
    for k, (val, pos) in enumerate(f["exterior"]):
        cx, cy = P(val, pos)
        cy += (-1 if val > 0 else 1) * (GAP + 5)       # pared sur (val > 0) → arriba en pantalla
        oid = f"plx_{k}_{n}"
        o.obj(cx - 10, cy - 3, 20, 6, C_FIX, radius=3, oid=oid, extra=lit(),
              preview=C_ON if PREVIEW_ON else C_FIX)
        reg_lights.setdefault(3, []).append(oid)
    # Ventanas sobre la pared y botón con el % de la persiana
    reg_covers = {}
    for cover, (axis, val), a, b, side in f["windows"]:
        if axis == "x":
            (sxa, sy), (sxb, _) = P(val, a), P(val, b)
            rect = (sxa, sy - BAR / 2, sxb - sxa, BAR)
        else:
            (sx, sya), (_, syb) = P(a, val), P(b, val)
            rect = (sx - BAR / 2, syb, BAR, sya - syb)
        oid = f"pwb_{cover}" if cover else None
        o.obj(*rect, C_FIX, radius=BAR // 2, oid=oid, preview=0x7CC8FF if (cover and PREVIEW_ON) else C_FIX,
              obstacle=True)
        if not cover:
            continue
        rx, ry, rw, rh = rect
        cx, cy = rx + rw / 2, ry + rh / 2
        if isinstance(side, tuple):       # posición y tamaño a mano: ((x, y) en metros, ancho, alto)
            (cx, cy), cw, ch = P(*side[0]), side[1], side[2]
            o.chip(cover, cx, cy, "100%", width=cw, height=ch)
        else:
            if axis == "x":
                cy += (1 if val == 0 else -1) * -(BAR / 2 + 5 + CHIP_H / 2)   # pared x = 0 (abajo) → sube; x = W → baja
            else:
                cx += (1 if val == 0 else -1) * (BAR / 2 + 5 + CHIP_W / 2)    # trasera (izq.) → derecha; fachada → izq.
            o.chip(cover, cx, cy, "100%")
        reg_covers[cover] = (f"pwc_{cover}", f"pwl_{cover}", oid)
    # Nombres de las salas
    for rid, name, rects, light, lpos in f["rooms"]:
        if name and lpos:
            o.label(name, *P(*lpos))
    for name, pos in f["labels"]:
        o.label(name, *P(*pos))
    return o, reg_lights, reg_covers


# ── Fachadas ──
def facade_view(i):
    fd = FACADES[i]
    bx0, by0, bx1, by1 = fd["bbox"]
    if fd["fit"] == "box":
        k = min(BOX_W / (bx1 - bx0), (BOX_H - 4) / (by1 - by0))
        ox = BOX_X + (BOX_W - (bx1 - bx0) * k) / 2
        oy = BOX_Y + (BOX_H - (by1 - by0) * k) / 2
    else:   # laterales: a lo ancho y apoyados abajo (arriba quedan los botones ◀ ▶)
        k = (BOX_W - 8) / (bx1 - bx0)
        ox = BOX_X + 4
        oy = BOX_Y + BOX_H - 4 - (by1 - by0) * k

    def P(px, py):
        return ox + (px - bx0) * k, oy + (py - by0) * k

    def R(a, b, c, d):
        (x0, y0), (x1, y1) = P(a, b), P(c, d)
        return x0, y0, x1 - x0, y1 - y0

    o = Out()
    for x, y, w, h in FAC_NAV:
        o.obstacles.append(("rect", (x, y, w, h)))
    for rect, color in fd["fills"]:
        o.obj(*R(*rect), color)
    for pts in fd["lines"]:
        o.line([P(*p) for p in pts], 3, C_LINE)
    for pts in fd["thin"]:
        o.line([P(*p) for p in pts], 2, C_FIX)
    for a, b, c, d in fd["doors"]:
        o.obj(*R(a, b, c, d), 0x232A35, radius=2, border=(2, C_LINE), obstacle=True)
        o.line([P(a + 27, b + 17), P(a + 27, d - 17)], 3, C_FRAME)
    reg_lights, reg_covers = {}, {}
    for w_i, (cover, light, (a, b, c, d), name, kind) in enumerate(fd["windows"]):
        x, y, w, h = R(a, b, c, d)
        inner = round(h) - 6
        extra, oid = "", None
        if light is not None:
            oid = f"pfg_{i}_{w_i}"
            extra += f"    checked:\n      bg_color: 0x{C_GLASS_ON:06X}\n"
            reg_lights.setdefault(light, []).append(oid)
        if cover:
            # Persiana: baja desde arriba; su alto lo fija panel::cover_refresh (100 - posición)
            slats = "".join(
                f"          - obj: {{x: 0, y: {yy}, width: 100%, height: 2, bg_color: 0x4E5868, bg_opa: COVER,"
                f" border_width: 0, radius: 0, pad_all: 0, clickable: false}}\n"
                for yy in range(5, inner, 7))
            extra += (f"    widgets:\n      - obj:\n          id: pfb_{cover}\n          align: TOP_MID\n"
                      f"          width: 100%\n          height: {inner}\n          bg_color: 0x{C_BLIND:06X}\n"
                      f"          bg_opa: COVER\n          border_width: 0\n          radius: 0\n          pad_all: 0\n"
                      f"          scrollable: false\n          clickable: false\n          widgets:\n{slats}")
        glass = C_GLASS_DARK if kind == "dark" else C_GLASS
        preview = C_GLASS_ON if (PREVIEW_ON and light is not None) else glass
        o.obj(x, y, w, h, glass, radius=2, border=(3 if w > 30 else 2, C_FRAME), oid=oid, extra=extra,
              preview=preview, obstacle=True)
        if PREVIEW_ON and cover:
            o.shapes.append(("rect", (round(x) + 3, round(y) + 3, round(w) - 6, round(inner * 0.4)), C_BLIND, 0, None))
        if cover:
            text = f"{name} · 100%"
            cw = text_size(text, "f_small")[0] + 26
            o.chip(cover, x + w / 2, y + h + 9 + CHIP_H / 2, text, width=cw, facade=True)
            reg_covers[cover] = (f"pfc_{cover}", f"pfl_{cover}", f"pfb_{cover}", inner, name)
    # Luces exteriores: farol en la pared con halo cuando está encendida
    for e_i, (px, py) in enumerate(fd["ext"]):
        cx, cy = P(px, py)
        hid, lid = f"pfh_{i}_{e_i}", f"pfx_{i}_{e_i}"
        o.obj(cx - 17, cy - 17, 34, 34, C_ON, radius=17, oid=hid,
              extra="    checked:\n      bg_opa: 35%\n",
              preview=0x5A4A20 if PREVIEW_ON else 0x161B22)
        o.yaml[-1] = o.yaml[-1].replace("    bg_opa: COVER\n", "    bg_opa: TRANSP\n", 1)
        o.obj(cx - 5, cy - 8, 10, 16, C_FIX, radius=3, oid=lid, extra=lit(),
              preview=C_ON if PREVIEW_ON else C_FIX, obstacle=True)
        reg_lights.setdefault(3, []).extend([hid, lid])
    return o, reg_lights, reg_covers


# ── Vista previa (aproximada: mismos rectángulos, líneas y textos que LVGL) ──
def preview(o, path, title, side_name=None):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (800, 480), (0x0E, 0x11, 0x16))
    d = ImageDraw.Draw(img)
    rgb = lambda c: ((c >> 16) & 255, (c >> 8) & 255, c & 255)
    d.rectangle((0, 0, 83, 479), fill=rgb(0x0A0D11))

    def ctext(t, cy, fname, c, cx=138):
        w, h = text_size(t, fname)
        d.text((cx - w / 2, cy - h / 2), t, fill=rgb(c), font=font(fname))
    # Columna (como en lvgl-ui.yaml): vistas, resumen y luces exteriores
    for k, t in enumerate(["Piso 1", "Piso 2", "Fachada"]):
        y = 6 + k * 68
        on = t == title
        d.rounded_rectangle((100, y, 175, y + 59), radius=14, fill=rgb(0x222A35 if on else 0x1A2029))
        ctext(t, y + 30, "f_small", 0xF5B841 if on else 0xC9CED6)
    d.rounded_rectangle((100, 212, 175, 383), radius=14, fill=rgb(0x171C24))
    if title == "Piso 1":
        ctext("1/3", 252, "f_body", 0xFFFFFF)
        ctext("acesas", 274, "f_small", 0xB8BEC7)
    elif side_name:
        ctext(side_name[0], 252, "f_small", 0xFFFFFF)
        ctext(side_name[1], 274, "f_small", 0xB8BEC7)
    ctext("5/7", 332, "f_body", 0xFFFFFF)
    ctext("abertas", 354, "f_small", 0xB8BEC7)
    d.rounded_rectangle((100, 394, 175, 473), radius=16, fill=rgb(0x3D2E0F))
    ctext("Exterior", 456, "f_small", 0xF5B841)
    for sh in o.shapes:
        if sh[0] == "rect":
            (x, y, w, h), c, r, border = sh[1], sh[2], sh[3], sh[4]
            d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=min(r, w // 2, h // 2), fill=rgb(c),
                                outline=rgb(border[1]) if border else None, width=border[0] if border else 0)
        elif sh[0] == "line":
            pts, wdt, c = sh[1], sh[2], sh[3]
            d.line(pts, fill=rgb(c), width=wdt, joint="curve")
        elif sh[0] == "text":
            (x, y, w, h), text, fname, c = sh[1], sh[2], sh[3], sh[4]
            d.text((x, y), text, fill=rgb(c), font=font(fname))
    if side_name:
        for (x, y, w, h), t in zip(FAC_NAV, ("‹ Oeste", "Leste ›")):
            d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=19, fill=rgb(0x1A2029))
            ctext(t, y + h / 2, "f_small", 0xF2F4F7, cx=x + w / 2)
    img.save(path)


def _seg_hits_rect(a, b, width, r):
    """¿El segmento a-b (con su grosor) pisa el rectángulo r? (muestreo cada 2 px)"""
    (x0, y0), (x1, y1) = a, b
    rx, ry, rw, rh = r
    m = width / 2
    n = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) / 2))
    for t in range(n + 1):
        px, py = x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n
        if rx - m < px < rx + rw + m and ry - m < py < ry + rh + m:
            return True
    return False


def check_overlaps(o, name):
    """Avisa si un texto o un botón pisa otro texto o botón, una línea o una ventana."""
    boxes = []
    for sh in o.shapes:
        if sh[0] == "text":
            boxes.append((sh[1], f"«{sh[2]}»"))
        elif sh[0] == "rect" and sh[2] == C_CHIP:
            boxes.append((sh[1], "botón"))
    bad = 0

    def inside(a, b):
        return b[0] >= a[0] and b[1] >= a[1] and b[0] + b[2] <= a[0] + a[2] and b[1] + b[3] <= a[1] + a[3]

    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, an = boxes[i]
            b, bn = boxes[j]
            if inside(a, b) or inside(b, a):
                continue
            if a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]:
                print(f"  ⚠ {name}: se solapan {an} y {bn}")
                bad += 1
    for r, rn in boxes:
        for kind, data in o.obstacles:
            if kind == "rect":
                x, y, w, h = data
                if r[0] < x + w and x < r[0] + r[2] and r[1] < y + h and y < r[1] + r[3]:
                    print(f"  ⚠ {name}: {rn} pisa un elemento en {data}")
                    bad += 1
            elif _seg_hits_rect(*data, r):
                print(f"  ⚠ {name}: {rn} pisa una línea {data[0]}–{data[1]}")
                bad += 1
    return bad


def build():
    regs = []
    views = []

    def reg_l(lights):
        for light, ids in lights.items():
            regs.extend(f"panel::light_objs[{light}].push_back(panel::obj_of(id({i})));" for i in ids)

    for n in (1, 2):
        o, lights, covers = floor_view(n)
        (PKG / f"widgets/plano_piso{n}.yaml").write_text("".join(o.yaml))
        views.append((o, f"piso{n}", f"Piso {n}", None))
        reg_l(lights)
        for cover, (cid, lid, bid) in covers.items():
            regs.append(f"panel::cover_views[{COVER_IDX[cover]}].push_back("
                        f"{{panel::obj_of(id({cid})), panel::obj_of(id({lid})), panel::obj_of(id({bid})), nullptr, 0, \"\"}});")
    for i, fd in enumerate(FACADES):
        o, lights, covers = facade_view(i)
        (PKG / f"widgets/plano_fachada_{i}.yaml").write_text("".join(o.yaml))
        views.append((o, f"fachada_{i}", "Fachada", (fd["name"], fd["dir"])))
        reg_l(lights)
        for cover, (cid, lid, blind, h, name) in covers.items():
            regs.append(f"panel::cover_views[{COVER_IDX[cover]}].push_back("
                        f"{{panel::obj_of(id({cid})), panel::obj_of(id({lid})), nullptr, panel::obj_of(id({blind})), {h}, \"{name} · \"}});")
    old = PKG / "widgets/plano_fachada.yaml"
    if old.exists():
        old.unlink()
    body = "\n".join("          " + r for r in regs)
    (PKG / "plano_gen.yaml").write_text(
        "# GENERADO por tools/gen_plano.py — no editar a mano\n"
        "# Enlaza cada luz y persiana con sus elementos del plano (los actualiza panel_helpers.h)\n"
        "script:\n  - id: plan_register\n    then:\n      - lambda: |-\n" + body + "\n")
    return views


if __name__ == "__main__":
    views = build()
    print("plantas, 4 fachadas y plano_gen.yaml generados")
    bad = sum(check_overlaps(o, name) for o, name, _, _ in views)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        out.mkdir(parents=True, exist_ok=True)
        PREVIEW_ON = True     # en la vista previa, todo "encendido" y las persianas a medias
        for o, name, title, side in build():
            preview(o, out / f"plano_{name}.png", title, side)
        PREVIEW_ON = False
        build()               # deja los YAML con los colores normales
        print(f"vista previa en {out}")
    print("sin solapes" if bad == 0 else f"{bad} solapes")
    sys.exit(1 if bad else 0)
