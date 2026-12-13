#!/usr/bin/env python3
"""Carcasa para el panel ESP32-8048S070C (7"), para imprimir en 3D. Genera tres STL:

  marco_frontal.stl   marco con la ventana de la pantalla. Se imprime con la cara vista sobre la cama.
  tapa_trasera.stl    tapa con hueco para batería y cargador, ranuras de ventilación y dos ojales
                      para colgarla de la pared. Se imprime con la cara de atrás sobre la cama.
  prueba_ajuste.stl   solo los primeros 5 mm del marco: sirve para comprobar que la placa encaja
                      antes de gastar el filamento de la pieza entera.

La pantalla no se sujeta por sus agujeros: queda encajada en el hueco del marco y la tapa la aprieta
por detrás con unos topes en los bordes. Las dos piezas se unen con 4 tornillos M3 x 16 por detrás (roscan directamente en el marco).

Medidas en mm. Eje X = lado largo, eje Y = lado corto, Z = 0 en la cara vista del marco.
Todas las medidas de la placa están arriba: si al imprimir la prueba no encaja, se cambian aquí
y se vuelve a ejecutar.

Uso:  python3 generar_carcasa.py   (necesita: pip install manifold3d trimesh numpy)
"""
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold

# ── Placa (medida con calibre) ──
PCB_L, PCB_W = 175.8, 107.8   # placa
STACK = 8.1                   # grosor del cristal + placa (de la cara del cristal a la parte de atrás de la placa)
GLASS_L, GLASS_W = 165.0, 100.0   # cristal de la pantalla (estimado; centrado en la placa)

# ── Holguras y grosores ──
CLR = 0.5          # holgura alrededor de la placa
FRONT = 2.0        # grosor de la cara frontal
MARGIN = 8.0       # ancho del borde alrededor de la placa (ahí van los tornillos)
RADIUS = 8.0       # radio de las esquinas exteriores
WINDOW_OVERLAP = 1.5   # cuánto tapa el marco del borde del cristal, por cada lado
CHAMFER = 1.5      # bisel de la ventana en la cara vista

FRAME_H = 12.0     # altura del marco: cara (2) + hueco de la placa (8.6) + 1.4
BACK_H = 18.0      # altura de la tapa: componentes de la placa + batería + fondo
FLOOR = 2.0        # grosor del fondo de la tapa
WALL = 2.4         # grosor de las paredes de la tapa

# ── Tornillos M3 en las esquinas ──
SCREW_PILOT = 2.6      # agujero en el marco para roscar el M3 directamente en el plástico
SCREW_CLEAR = 3.4      # paso del tornillo por la tapa
HEAD_D, HEAD_DEPTH = 6.2, 8.0   # alojamiento de la cabeza (desde la cara de atrás)
BOSS_R = 3.2

# ── USB-C en el lado corto (+X), centrado. Está detrás de la placa, a la altura de la unión de las piezas ──
USB_W, USB_H = 16.0, 8.0
USB_Z = FRONT + STACK + 1.6

# ── Hueco interior para la batería y el módulo cargador/elevador ──
BATT = (105.0, 66.0)       # hueco de la batería (LiPo plana de hasta ~10 mm de grueso)
BATT_X = -22.0
MODULE = (36.0, 28.0)      # módulo cargador + elevador a 5 V (p. ej. IP5306 o TP4056 + MT3608)
MODULE_X = 62.0
CRADLE_H = 4.0             # altura de las paredes bajas que los sujetan
SWITCH = (9.0, 4.5)        # interruptor deslizante SS12D00 en el lado largo inferior (-Y)

SEG = 64
OUT_L = PCB_L + 2 * (CLR + MARGIN)
OUT_W = PCB_W + 2 * (CLR + MARGIN)
POCKET_L, POCKET_W = PCB_L + 2 * CLR, PCB_W + 2 * CLR
OUT = Path(__file__).resolve().parent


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


# Tornillos en las diagonales de las esquinas, fuera de la placa
K = 4.2 / np.sqrt(2)
SCREWS = [(sx * (POCKET_L / 2 + K), sy * (POCKET_W / 2 + K)) for sx in (-1, 1) for sy in (-1, 1)]


def marco():
    m = slab(rrect(OUT_L, OUT_W, RADIUS), 0, FRAME_H)
    m -= slab(rrect(POCKET_L, POCKET_W, 0.8), FRONT, FRAME_H + 1)
    # Ventana con bisel hacia la cara vista
    wl, ww = GLASS_L - 2 * WINDOW_OVERLAP, GLASS_W - 2 * WINDOW_OVERLAP
    win = rrect(wl, ww, 2.0)
    m -= slab(win, -1, FRONT + 1)
    m -= Manifold.extrude(rrect(wl + 2 * CHAMFER, ww + 2 * CHAMFER, 2.0 + CHAMFER), CHAMFER,
                          scale_top=(wl / (wl + 2 * CHAMFER), ww / (ww + 2 * CHAMFER))).translate((0, 0, -0.001))
    # Agujeros para roscar los tornillos (no atraviesan la cara vista)
    for x, y in SCREWS:
        m -= cyl(x, y, FRONT + 1.0, FRAME_H, SCREW_PILOT / 2)
    # USB-C
    m -= box(OUT_L / 2, 0, USB_Z - USB_H / 2, 2 * (MARGIN + CLR) + 2, USB_W, USB_H)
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
            ex, ey = sx * (PCB_L / 2 - 1.0), sy * (PCB_W / 2 - 1.0)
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
        for y in (OUT_W / 2 - 8, -(OUT_W / 2 - 8)):
            t -= box(x, y, z1 - FLOOR - 1, 10, 2.4, FLOOR + 2)
    # Ojales para colgar, entre la batería y las ranuras de arriba (+Y = arriba en la pared).
    # Cabeza de tornillo Ø 9, cuello Ø 4.5; la pantalla baja 8 mm al colgarla.
    for x in (-50, 50):
        y = BATT[1] / 2 + 8
        t -= cyl(x, y, z1 - FLOOR - 1, FLOOR + 2, 4.5)
        t -= box(x, y + 4, z1 - FLOOR - 1, 4.6, 8, FLOOR + 2)
        t -= cyl(x, y + 8, z1 - FLOOR - 1, FLOOR + 2, 2.3)
    # USB-C e interruptor de la batería
    t -= box(OUT_L / 2, 0, USB_Z - USB_H / 2, 2 * WALL + 2, USB_W, USB_H)
    t -= box(MODULE_X, -OUT_W / 2, z0 + 7, SWITCH[0], 2 * WALL + 2, SWITCH[1])
    return t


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
    fr = marco()
    guardar(fr, "marco_frontal.stl")
    guardar(tapa(), "tapa_trasera.stl", voltear=True)
    guardar(fr ^ box(0, 0, -1, OUT_L + 2, OUT_W + 2, 6), "prueba_ajuste.stl")
