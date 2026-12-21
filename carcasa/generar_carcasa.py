#!/usr/bin/env python3
"""Carcasa para el panel ESP32-8048S070C (7"), para imprimir en 3D. Genera tres STL:

  marco_frontal.stl   marco con la ventana de la pantalla. Se imprime con la cara vista sobre la cama.
  tapa_trasera.stl    tapa con hueco para batería y cargador, ranuras de ventilación y dos ojales
                      para colgarla de la pared. Se imprime con la cara de atrás sobre la cama.
  prueba_ajuste.stl   la cara del marco y un anillo fino que llega hasta la placa: sirve para comprobar
                      que la ventana coincide con la pantalla y que la placa encaja, gastando poco filamento.

La pantalla no se sujeta por sus agujeros: queda encajada en el hueco del marco y la tapa la aprieta
por detrás con unos topes en los bordes. Las dos piezas se unen con 4 tornillos M3 x 16 por detrás
(roscan directamente en el marco).

Medidas en mm (carcasa/pdf_tamaños_esp32_pantalla.pdf y fotos del panel encendido).
Ejes, mirando el panel de frente y colgado:
  X = lado largo; +X = lado del USB-C (a la IZQUIERDA visto de frente)
  Y = lado corto; +Y = arriba (borde de arriba de la interfaz)
  Z = 0 en la cara vista del marco, crece hacia la pared.
El área activa de la pantalla NO está centrada en la placa. La carcasa se centra en la ventana,
así que el borde visible queda igual por los cuatro lados y la placa va algo desplazada dentro.

Uso:  python3 generar_carcasa.py   (necesita: pip install manifold3d trimesh numpy)
"""
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold

# ── Placa (medida con calibre) ──
PCB_L, PCB_W = 175.8, 107.8   # placa
STACK = 8.1                   # de la cara del cristal a la parte de atrás de la placa (sin componentes)

# Distancia de cada borde de la placa al área activa (la zona que se ilumina).
# Lado USB y arriba/abajo: medidas del PDF contrastadas con fotos de la pantalla encendida.
# El lado opuesto al USB en el PDF pone 14,4, pero no cuadra con el largo de la placa
# (10,3 + 154,2 de área activa + 14,4 = 178,9 > 175,8); en las fotos sale 11,4–12,2.
ACT_USB, ACT_OPP = 10.3, 11.4     # lados cortos: +X (USB) y −X
ACT_TOP, ACT_BOT = 6.9, 12.5      # lados largos: +Y (arriba) y −Y (abajo, donde está el flex)
# Distancia de cada borde de la placa al cristal negro (solo se usa para comprobar que el marco lo pisa)
GLASS_USB, GLASS_OPP, GLASS_TOP, GLASS_BOT = 6.3, 4.6, 2.2, 2.4
WIN_MARGIN = 0.75  # la ventana es esto más grande que el área activa, por cada lado

# Flex naranja de la pantalla: dobla por el borde de abajo (−Y) y sobresale ~1,5 mm de la placa.
# Va de 52 a 73 mm del borde del USB hacia el otro lado.
FPC_FROM, FPC_TO, FPC_DEPTH = 50.0, 76.0, 2.5

# ── Holguras y grosores ──
CLR = 0.5          # holgura alrededor de la placa
FRONT = 2.0        # grosor de la cara frontal
MARGIN = 9.5       # ancho mínimo del borde alrededor de la placa (ahí van los tornillos)
RADIUS = 9.5       # radio de las esquinas exteriores
CHAMFER = 1.5      # bisel de la ventana en la cara vista

FRAME_H = 12.0     # altura del marco: cara (2) + hueco de la placa (8,1) + 1,9
BACK_H = 18.0      # altura de la tapa: componentes de la placa + batería + fondo
FLOOR = 2.0        # grosor del fondo de la tapa
WALL = 2.4         # grosor de las paredes de la tapa

# ── Tornillos M3 en las esquinas ──
SCREW_PILOT = 2.6      # agujero en el marco para roscar el M3 directamente en el plástico
SCREW_CLEAR = 3.4      # paso del tornillo por la tapa
HEAD_D, HEAD_DEPTH = 6.2, 8.0   # alojamiento de la cabeza (desde la cara de atrás)
BOSS_R = 3.2
SCREW_OFF = 4.2        # distancia de la esquina del hueco de la placa al tornillo, en diagonal

# ── USB-C en el lado corto +X, centrado en la placa, detrás de ella (a la altura de la unión) ──
USB_W, USB_H = 16.0, 8.0
USB_Z = FRONT + STACK + 1.6

# ── Hueco interior para la batería y el módulo cargador/elevador ──
BATT = (105.0, 66.0)       # hueco de la batería (LiPo plana de hasta ~10 mm de grueso)
BATT_X = -22.0
MODULE = (36.0, 28.0)      # módulo cargador + elevador a 5 V (p. ej. IP5306 o TP4056 + MT3608)
MODULE_X = 62.0
CRADLE_H = 4.0             # altura de las paredes bajas que los sujetan
SWITCH = (9.0, 4.5)        # interruptor deslizante SS12D00 en el lado largo de abajo (−Y)

TEST_RING = 1.6            # grosor de la pared de la pieza de prueba
SEG = 64

# ── Geometría derivada. Origen = centro de la ventana = centro de la carcasa ──
WIN_L = PCB_L - ACT_USB - ACT_OPP + 2 * WIN_MARGIN
WIN_W = PCB_W - ACT_TOP - ACT_BOT + 2 * WIN_MARGIN
PX = -(ACT_OPP - ACT_USB) / 2      # centro de la placa respecto a la ventana
PY = -(ACT_BOT - ACT_TOP) / 2
POCKET_L, POCKET_W = PCB_L + 2 * CLR, PCB_W + 2 * CLR
OUT_L = 2 * (POCKET_L / 2 + abs(PX) + MARGIN)
OUT_W = 2 * (POCKET_W / 2 + abs(PY) + MARGIN)
OUT = Path(__file__).resolve().parent

# El marco tiene que pisar el cristal al menos 2 mm por cada lado
for nombre, act, glass in (("USB", ACT_USB, GLASS_USB), ("opuesto", ACT_OPP, GLASS_OPP),
                           ("arriba", ACT_TOP, GLASS_TOP), ("abajo", ACT_BOT, GLASS_BOT)):
    assert act - WIN_MARGIN - glass >= 2.0, f"la ventana se sale del cristal por el lado {nombre}"


def rrect(l, w, r):
    """Rectángulo de esquinas redondeadas centrado en el origen."""
    r = min(r, l / 2 - 0.01, w / 2 - 0.01)
    if r <= 0:
        return CrossSection.square((l, w), center=True)
    return CrossSection.square((l - 2 * r, w - 2 * r), center=True).offset(r, JoinType.Round, circular_segments=SEG)


def slab(cs, z0, z1):
    return Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def box(cx, cy, z0, lx, ly, lz):
    return Manifold.cube((lx, ly, lz), center=True).translate((cx, cy, z0 + lz / 2))


def cyl(cx, cy, z0, h, r):
    return Manifold.cylinder(h, r, r, SEG).translate((cx, cy, z0))


# Tornillos en la diagonal de cada esquina del hueco de la placa
K = SCREW_OFF / np.sqrt(2)
SCREWS = [(PX + sx * (POCKET_L / 2 + K), PY + sy * (POCKET_W / 2 + K)) for sx in (-1, 1) for sy in (-1, 1)]


def _pared_minima():
    """Plástico que queda entre el alojamiento de la cabeza y el borde exterior (esquinas redondeadas)."""
    cx, cy = OUT_L / 2 - RADIUS, OUT_W / 2 - RADIUS
    peor = 99.0
    for x, y in SCREWS:
        dx, dy = max(abs(x) - cx, 0), max(abs(y) - cy, 0)
        borde = RADIUS - np.hypot(dx, dy) if (dx and dy) else min(OUT_L / 2 - abs(x), OUT_W / 2 - abs(y))
        peor = min(peor, borde - HEAD_D / 2)
    return peor


assert _pared_minima() >= 1.5, "los tornillos quedan demasiado cerca del borde"


def marco():
    m = slab(rrect(OUT_L, OUT_W, RADIUS), 0, FRAME_H)
    m -= slab(rrect(POCKET_L, POCKET_W, 0.8), FRONT, FRAME_H + 1).translate((PX, PY, 0))
    # Ventana con bisel hacia la cara vista
    m -= slab(rrect(WIN_L, WIN_W, 1.0), -1, FRONT + 1)
    m -= Manifold.extrude(rrect(WIN_L + 2 * CHAMFER, WIN_W + 2 * CHAMFER, 1.0 + CHAMFER), CHAMFER,
                          scale_top=(WIN_L / (WIN_L + 2 * CHAMFER), WIN_W / (WIN_W + 2 * CHAMFER))
                          ).translate((0, 0, -0.001))
    # Hueco para el flex de la pantalla, que sobresale por el borde de abajo
    fx0, fx1 = PX + PCB_L / 2 - FPC_TO, PX + PCB_L / 2 - FPC_FROM
    m -= box((fx0 + fx1) / 2, PY - PCB_W / 2 - FPC_DEPTH / 2 + 0.5, FRONT, fx1 - fx0, FPC_DEPTH + 1, FRAME_H)
    # Agujeros para roscar los tornillos (no atraviesan la cara vista)
    for x, y in SCREWS:
        m -= cyl(x, y, FRONT + 1.0, FRAME_H, SCREW_PILOT / 2)
    # USB-C
    m -= box(OUT_L / 2, PY, USB_Z - USB_H / 2, 2 * (OUT_L / 2 - PX - PCB_L / 2) + 2, USB_W, USB_H)
    return m


def tapa():
    z0, z1 = FRAME_H, FRAME_H + BACK_H
    t = slab(rrect(OUT_L, OUT_W, RADIUS), z0, z1)
    inner = slab(rrect(OUT_L - 2 * WALL, OUT_W - 2 * WALL, RADIUS - WALL), z0 - 1, z1 - FLOOR)
    bosses = Manifold()
    for x, y in SCREWS:
        bosses += cyl(x, y, z0, BACK_H, BOSS_R + 1.2)
    t -= inner - bosses
    # Topes que aprietan la placa por detrás (en sus bordes, donde no hay componentes)
    pcb_back = FRONT + STACK + 0.1
    for sx in (-1, 1):
        for sy in (-1, 1):
            ex, ey = PX + sx * (PCB_L / 2 - 1.0), PY + sy * (PCB_W / 2 - 1.0)
            t += box(ex - sx * 6, ey, pcb_back, 12, 2.0, z0 - pcb_back + 0.5)
            t += box(ex, ey - sy * 6, pcb_back, 2.0, 12, z0 - pcb_back + 0.5)
    for x, y in SCREWS:
        t -= cyl(x, y, z0 - 1, BACK_H + 2, SCREW_CLEAR / 2)
        t -= cyl(x, y, z1 - HEAD_DEPTH, HEAD_DEPTH + 1, HEAD_D / 2)
    # Soportes de la batería y del módulo (paredes bajas sobre el fondo)
    fz = z1 - FLOOR
    for (cx, (lx, ly)) in ((BATT_X, BATT), (MODULE_X, MODULE)):
        ring = box(cx, 0, fz - CRADLE_H, lx + 4, ly + 4, CRADLE_H) - box(cx, 0, fz - CRADLE_H - 1, lx, ly, CRADLE_H + 2)
        # aberturas para los cables
        ring -= box(cx + lx / 2, 0, fz - CRADLE_H - 1, 10, 14, CRADLE_H + 2)
        ring -= box(cx - lx / 2, 0, fz - CRADLE_H - 1, 10, 14, CRADLE_H + 2)
        t += ring
    # Ventilación: ranuras en el fondo, arriba y abajo (fuera de la batería y del módulo)
    for i in range(7):
        x = -60 + i * 20
        for y in (OUT_W / 2 - 9, -(OUT_W / 2 - 9)):
            t -= box(x, y, z1 - FLOOR - 1, 10, 2.4, FLOOR + 2)
    # Ojales para colgar, entre la batería y las ranuras de arriba (+Y = arriba en la pared).
    # Cabeza de tornillo Ø 9, cuello Ø 4,5; la pantalla baja 8 mm al colgarla.
    for x in (-50, 50):
        y = BATT[1] / 2 + 8
        t -= cyl(x, y, z1 - FLOOR - 1, FLOOR + 2, 4.5)
        t -= box(x, y + 4, z1 - FLOOR - 1, 4.6, 8, FLOOR + 2)
        t -= cyl(x, y + 8, z1 - FLOOR - 1, FLOOR + 2, 2.3)
    # USB-C e interruptor de la batería
    t -= box(OUT_L / 2, PY, USB_Z - USB_H / 2, 2 * WALL + 2, USB_W, USB_H)
    t -= box(MODULE_X, -OUT_W / 2, z0 + 7, SWITCH[0], 2 * WALL + 2, SWITCH[1])
    return t


def prueba(fr):
    """Cara del marco y un anillo fino alrededor de la placa, hasta pasar su parte de atrás."""
    zona = slab(rrect(POCKET_L + 2 * TEST_RING, POCKET_W + 2 * TEST_RING, 0.8 + TEST_RING),
                -1, FRONT + STACK + 0.5).translate((PX, PY, 0))
    return fr ^ zona


def guardar(m, nombre, voltear=False):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts))
    if voltear:  # cara de atrás sobre la cama
        tm.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
    tm.apply_translation((0, 0, -tm.bounds[0][2]))
    tm.export(OUT / nombre)
    lx, ly, lz = tm.extents
    print(f"{nombre}: {lx:.1f} x {ly:.1f} x {lz:.1f} mm, {tm.volume / 1000:.0f} cm³, estanca={tm.is_watertight}")
    return tm


if __name__ == "__main__":
    print(f"ventana {WIN_L:.1f} x {WIN_W:.1f} mm; placa desplazada ({PX:+.2f}, {PY:+.2f}) mm; "
          f"borde visible {OUT_L / 2 - WIN_L / 2:.1f} (lados) / {OUT_W / 2 - WIN_W / 2:.1f} (arriba y abajo) mm; "
          f"pared mínima en tornillos {_pared_minima():.1f} mm")
    fr = marco()
    guardar(fr, "marco_frontal.stl")
    guardar(tapa(), "tapa_trasera.stl", voltear=True)
    guardar(prueba(fr), "prueba_ajuste.stl")
