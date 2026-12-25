"""Carcasa de sobremesa para el panel ESP32-8048S070C (7"), con soporte de trípode inclinado 10°.

Se genera en Blender (probado con 4.5 LTS), sin abrir la interfaz:

    blender -b --python carcasa/sobremesa/carcasa_sobremesa.py                  # piezas, comprobaciones y .blend
    blender -b --python carcasa/sobremesa/carcasa_sobremesa.py -- --render      # además, renders (~1 min con CPU)
    (tras --render se puede poner otra imagen para la pantalla; por defecto pantalla_demo.png, solo ilustrativa)

Piezas (STL, ya en la postura de impresión, sin soportes):
  cuerpo.stl    frente + paredes de una pieza. Cara vista sobre la cama (mejor placa texturizada).
  tapa.stl      tapa trasera atornillada con 4 M3 avellanados. Cara de fuera sobre la cama.
  soporte.stl   trípode: cuna inclinada 10° donde se apoya el canto de abajo, dos patas delante y una detrás.

Ejes del panel (como en ../generar_carcasa.py), mirándolo de frente:
  X = lado largo; +X = lado del USB-C (a la IZQUIERDA visto de frente)
  Y = lado corto; +Y = arriba
  Z = 0 en la cara vista, crece hacia atrás.
Origen = centro de la ventana. El área activa no está centrada en la placa: la carcasa se centra en la
ventana para que el marco se vea igual a los lados y arriba; abajo queda una barbilla algo mayor, que
tapa en parte el labio de la cuna.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent

# ── Placa (medidas de ../README.md y ../generar_carcasa.py) ──
PCB_L, PCB_W = 175.8, 107.8
STACK = 8.1                        # del cristal a la cara de atrás de la placa
ACT_USB, ACT_OPP = 10.3, 11.4      # borde de la placa → área activa, lados cortos (+X USB, −X)
ACT_TOP, ACT_BOT = 6.9, 12.5       # lados largos (+Y arriba, −Y abajo, donde dobla el flex)
GLASS_USB, GLASS_OPP, GLASS_TOP, GLASS_BOT = 6.3, 4.6, 2.2, 2.4   # borde de la placa → cristal negro
WIN_MARGIN = 0.75                  # la ventana es esto más grande que el área activa, por lado
FPC_FROM, FPC_TO, FPC_DEPTH = 50.0, 76.0, 2.5   # flex naranja en el borde de abajo, medido desde el lado USB
COMP = 7.0                         # hueco para los componentes de detrás de la placa (USB-C, módulo, conectores)

# ── Cuerpo ──
CLR = 0.4          # holgura de la placa por lado
FRONT = 1.8        # grosor de la cara vista
SIDE_WALL = 2.2    # pared mínima en los lados cortos
BEZEL = None       # marco visible a los lados y arriba (se calcula: igual que el de los lados)
CHIN_WALL = 7.0    # pared de abajo (aloja dos tornillos); el de arriba también queda de ~6,7 mm
RADIUS = 6.0       # radio de las esquinas
EDGE_CH = 1.0      # chaflán del canto delantero (imprime limpio sobre la cama, a diferencia de un redondeo)
BACK_FIL = 1.2     # redondeo del canto trasero de la tapa
WIN_CH = 1.0       # bisel de la ventana
TAPA = 2.0         # grosor de la tapa
LIP_D, LIP_W, LIP_CLR = 1.5, 1.2, 0.25   # reborde de la tapa que entra en el cuerpo (centra la tapa)
SCREW_X = 62.0     # tornillos a ±SCREW_X, dentro de las paredes de arriba y abajo
PILOT = 2.6        # M3 roscando en el plástico (o 4,0 para inserto de latón M3 corto)
SCREW_CLEAR, CSK_D = 3.4, 6.4   # paso y avellanado para M3 x 10 cabeza plana (DIN 965)
USB_W, USB_H = 13.0, 7.5        # hueco para la carcasa del conector del cable

# ── Soporte (trípode) ──
TILT = 10.0        # grados hacia atrás
SLOT_CLR = 0.6     # holgura total de la ranura (grosor del panel + esto)
CR_LEN = 130.0     # largo de la cuna
CR_FLOOR = 4.0     # suelo bajo el panel
CR_FRONT, CR_LIP = 3.0, 7.0      # pared delantera: grosor y altura (tapa la barbilla, no la pantalla)
CR_REAR, CR_BACK = 4.0, 26.0     # pared trasera: grosor y altura
CR_Z0 = 11.0       # altura del canto delantero del suelo de la ranura (el de atrás queda ~3,4 mm más bajo, por encima de las patas)
LEG_T, LEG_W = 6.0, 16.0         # patas planas sobre la mesa
FOOT_FRONT = (72.0, -26.0)       # patas delanteras en (±x, y); +y = hacia atrás
FOOT_REAR = (0.0, 82.0)
FIN_T = 7.0                      # nervio que une la pared trasera con la pata de atrás
PAD_D, PAD_H = 10.4, 1.0         # alojamiento de los tacos de goma (Ø10 adhesivos) bajo las patas

SEG = 12   # segmentos por esquina redondeada

# ── Geometría derivada ──
WIN_L = PCB_L - ACT_USB - ACT_OPP + 2 * WIN_MARGIN
WIN_W = PCB_W - ACT_TOP - ACT_BOT + 2 * WIN_MARGIN
PX = -(ACT_OPP - ACT_USB) / 2          # centro de la placa respecto a la ventana
PY = -(ACT_BOT - ACT_TOP) / 2
POCKET_L, POCKET_W = PCB_L + 2 * CLR, PCB_W + 2 * CLR
OUT_L = 2 * (POCKET_L / 2 + abs(PX) + SIDE_WALL)
BEZEL = (OUT_L - WIN_L) / 2
TOP_Y = WIN_W / 2 + BEZEL                       # borde de arriba: mismo marco que a los lados
BOT_Y = PY - POCKET_W / 2 - CHIN_WALL           # borde de abajo
OUT_W = TOP_Y - BOT_Y
OUT_CY = (TOP_Y + BOT_Y) / 2
PCB_BACK = FRONT + STACK
BODY_D = PCB_BACK + COMP
DEPTH = BODY_D + TAPA
TOP_WALL = TOP_Y - (PY + POCKET_W / 2)
SCREWS = [(sx * SCREW_X, y) for sx in (-1, 1)
          for y in ((TOP_Y + PY + POCKET_W / 2) / 2, (BOT_Y + PY - POCKET_W / 2) / 2)]
USB_Z = PCB_BACK + 1.6

for nombre, act, glass in (("USB", ACT_USB, GLASS_USB), ("opuesto", ACT_OPP, GLASS_OPP),
                           ("arriba", ACT_TOP, GLASS_TOP), ("abajo", ACT_BOT, GLASS_BOT)):
    assert act - WIN_MARGIN - glass >= 2.0, f"la ventana se sale del cristal por el lado {nombre}"
assert TOP_WALL >= PILOT + 3.0 and CHIN_WALL >= PILOT + 3.0, "no caben los tornillos en las paredes"
assert USB_Z + USB_H / 2 < BODY_D, "el hueco del USB se mete en la tapa"
assert CR_Z0 - (DEPTH + SLOT_CLR) * math.sin(math.radians(TILT)) > LEG_T + 1, "las patas tapan el fondo de la ranura"


# ───────────────────────── utilidades de malla ─────────────────────────
def rr(l, w, r, cx=0.0, cy=0.0, seg=SEG):
    """Contorno de un rectángulo de esquinas redondeadas, en sentido antihorario."""
    r = max(min(r, l / 2 - 1e-3, w / 2 - 1e-3), 1e-3)
    pts = []
    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = cx + qx * (l / 2 - r), cy + qy * (w / 2 - r)
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def circle(r, cx=0.0, cy=0.0, n=40):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect(l, w, cx=0.0, cy=0.0):
    return [(cx + l / 2, cy + w / 2), (cx - l / 2, cy + w / 2), (cx - l / 2, cy - w / 2), (cx + l / 2, cy - w / 2)]


def new_obj(name, bm):
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def loft3d(name, loops):
    """Sólido que une contornos 3D con el mismo número de puntos (tapas en el primero y el último)."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in loop] for loop in loops]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(vs[0])))
    bm.faces.new(vs[-1])
    return new_obj(name, bm)


def loft(name, layers):
    """layers = [(contorno 2D en XY, z), ...]"""
    return loft3d(name, [[(x, y, z) for x, y in pts] for pts, z in layers])


def prism(name, pts, z0, z1):
    return loft(name, [(pts, z0), (pts, z1)])


def extrude_x(name, pts_yz, x0, x1):
    """Perfil en el plano YZ (antihorario visto desde +X) extruido de x0 a x1."""
    return loft3d(name, [[(x0, y, z) for y, z in pts_yz], [(x1, y, z) for y, z in pts_yz]])


def apply_bool(ob, other, op):
    m = ob.modifiers.new("b", "BOOLEAN")
    m.operation, m.object, m.solver = op, other, "MANIFOLD"
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(other)
    return ob


def cut(ob, *cutters):
    for c in cutters:
        apply_bool(ob, c, "DIFFERENCE")
    return ob


def add(ob, *parts):
    for p in parts:
        apply_bool(ob, p, "UNION")
    return ob


def stats(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    manifold = all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts)
    vol = bm.calc_volume(signed=True)
    bm.free()
    xs = [v.co for v in ob.data.vertices]
    lo = Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs)))
    hi = Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
    return manifold, vol, lo, hi


def overlap_volume(a, b):
    """Volumen común de dos objetos (copias), para comprobar que las piezas no se pisan."""
    ca, cb = a.copy(), b.copy()
    ca.data, cb.data = a.data.copy(), b.data.copy()
    for c in (ca, cb):
        bpy.context.scene.collection.objects.link(c)
    apply_bool(ca, cb, "INTERSECT")
    _, vol, _, _ = stats(ca) if len(ca.data.vertices) else (True, 0.0, None, None)
    bpy.data.objects.remove(ca)
    return abs(vol)


# ───────────────────────── piezas ─────────────────────────
def cuerpo():
    L, W, R, c, cy = OUT_L, OUT_W, RADIUS, EDGE_CH, OUT_CY
    ob = loft("cuerpo", [(rr(L - 2 * c, W - 2 * c, R - c, cy=cy), 0), (rr(L, W, R, cy=cy), c),
                         (rr(L, W, R, cy=cy), BODY_D)])
    # Hueco de la placa (abierto por detrás) y ventana con bisel
    cut(ob, prism("hueco", rr(POCKET_L, POCKET_W, 0.8, PX, PY), FRONT, BODY_D + 1))
    win = rr(WIN_L, WIN_W, 1.0)
    cut(ob, loft("ventana", [(rr(WIN_L + 2 * WIN_CH + 0.2, WIN_W + 2 * WIN_CH + 0.2, 1.0 + WIN_CH), -0.1),
                             (win, WIN_CH), (win, FRONT + 1)]))
    # Flex de la pantalla, que sobresale por el borde de abajo
    usb_edge = PX + PCB_L / 2
    fx0, fx1 = usb_edge - FPC_TO, usb_edge - FPC_FROM
    cut(ob, prism("flex", rect(fx1 - fx0, FPC_DEPTH + 1, (fx0 + fx1) / 2, PY - POCKET_W / 2 - FPC_DEPTH / 2 + 0.5),
                  FRONT, PCB_BACK + 1))
    # USB-C en el lado corto +X, centrado en la placa (hueco redondeado en el plano YZ)
    cut(ob, extrude_x("usb", [(PY + y, USB_Z + z) for y, z in rr(USB_W, USB_H, 2.0)],
                      PX + POCKET_L / 2 - 1, OUT_L / 2 + 1))
    # Agujeros para los tornillos de la tapa
    for x, y in SCREWS:
        cut(ob, prism("piloto", circle(PILOT / 2, x, y, 24), BODY_D - 11, BODY_D + 1))
    return ob


def tapa():
    L, W, R, f, cy = OUT_L, OUT_W, RADIUS, BACK_FIL, OUT_CY
    layers = [(rr(L, W, R, cy=cy), BODY_D)]
    for i in range(7):
        a = math.radians(90 * i / 6)
        inset = f * (1 - math.cos(a))
        layers.append((rr(L - 2 * inset, W - 2 * inset, R - inset, cy=cy), DEPTH - f + f * math.sin(a)))
    layers[1] = (layers[1][0], DEPTH - f)
    ob = loft("tapa", layers)
    # Reborde que entra en el hueco del cuerpo y centra la tapa
    lo, li = POCKET_L - 2 * LIP_CLR, POCKET_W - 2 * LIP_CLR
    ring = prism("reborde", rr(lo, li, 0.6, PX, PY), BODY_D - LIP_D, BODY_D + 0.01)
    cut(ring, prism("reborde_i", rr(lo - 2 * LIP_W, li - 2 * LIP_W, 0.3, PX, PY), BODY_D - LIP_D - 1, BODY_D + 1))
    # sin reborde delante del USB-C, para que entre la carcasa del conector del cable
    cut(ring, prism("usb_reborde", rect(10, USB_W + 2, PX + POCKET_L / 2, PY), BODY_D - LIP_D - 1, BODY_D + 1))
    add(ob, ring)
    # Topes en L que aprietan las esquinas de la placa por detrás (ahí no hay componentes)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ex, ey = PX + sx * (PCB_L / 2 - 1.6), PY + sy * (PCB_W / 2 - 1.6)
            add(ob, prism("tope", rect(12, 1.6, ex - sx * 5.2, ey), PCB_BACK, BODY_D + 0.01),
                prism("tope", rect(1.6, 12, ex, ey - sy * 5.2), PCB_BACK, BODY_D + 0.01))
    # Tornillos avellanados
    for x, y in SCREWS:
        cut(ob, prism("paso", circle(SCREW_CLEAR / 2, x, y, 24), BODY_D - 1, DEPTH + 1),
            loft("avellanado", [(circle(SCREW_CLEAR / 2, x, y, 24), DEPTH - (CSK_D - SCREW_CLEAR) / 2),
                                (circle(CSK_D / 2, x, y, 24), DEPTH), (circle(CSK_D / 2, x, y, 24), DEPTH + 1)]))
    # Ventilación: dos filas arriba (sale el calor) y una por encima de la pared trasera de la cuna
    for row_y in (TOP_Y - 14, TOP_Y - 20, BOT_Y + CR_BACK + 10):
        for i in range(9):
            cut(ob, prism("rejilla", rr(14, 2.4, 1.19, -56 + 14 * i, row_y), BODY_D - 1, DEPTH + 1))
    return ob


def tilted(t, s):
    """(t, s) de la cuna → (y, z) del soporte. t: grosor del panel hacia atrás; s: hacia arriba por el panel."""
    a = math.radians(TILT)
    return (t * math.cos(a) + s * math.sin(a), CR_Z0 + s * math.cos(a) - t * math.sin(a))


def soporte():
    T = DEPTH + SLOT_CLR
    prof_ts = [(-CR_FRONT, -40), (T + CR_REAR, -40), (T + CR_REAR, CR_BACK - 1.0), (T + CR_REAR - 1.0, CR_BACK),
               (T + 1.0, CR_BACK), (T, CR_BACK - 1.5), (T, 0), (0, 0), (0, CR_LIP - 1.2), (-0.8, CR_LIP),
               (-CR_FRONT + 0.8, CR_LIP), (-CR_FRONT, CR_LIP - 0.8)]
    prof = [tilted(t, s) for t, s in prof_ts]
    ob = extrude_x("soporte", prof[::-1], -CR_LEN / 2, CR_LEN / 2)   # extrude_x quiere antihorario visto desde +X
    # Patas: tres brazos planos que salen del centro de la cuna
    hub_y = tilted(T / 2, 0)[0]
    for fx, fy in ((-FOOT_FRONT[0], FOOT_FRONT[1]), FOOT_FRONT, FOOT_REAR):
        dx, dy = fx, fy - hub_y
        ln = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        pts = rr(ln + LEG_W, LEG_W, LEG_W / 2 - 0.01, seg=16)
        ca, sa = math.cos(ang), math.sin(ang)
        mx, my = fx / 2, (fy + hub_y) / 2
        pts = [(mx + x * ca - y * sa, my + x * sa + y * ca) for x, y in pts]
        add(ob, prism("pata", pts, -1, LEG_T))
    # Nervio entre la pared trasera y la pata de atrás
    ty, tz = tilted(T + CR_REAR - 0.5, CR_BACK - 2.0)
    wy, wz = tilted(T + CR_REAR - 0.5, 0)    # dentro de la pared trasera, a la altura del suelo de la ranura
    fin = [(wy, -1), (FOOT_REAR[1] - LEG_W / 2, -1), (FOOT_REAR[1] - LEG_W / 2, LEG_T), (ty, tz), (wy, wz)]
    add(ob, extrude_x("nervio", fin[::-1], -FIN_T / 2, FIN_T / 2))
    # Todo lo que queda por debajo de la mesa, fuera; y huecos para los tacos de goma
    cut(ob, prism("mesa", rect(400, 400), -50, 0))
    for fx, fy in ((-FOOT_FRONT[0], FOOT_FRONT[1]), FOOT_FRONT, FOOT_REAR):
        cut(ob, prism("taco", circle(PAD_D / 2, fx, fy, 32), -1, PAD_H))
    return ob


def panel_to_stand():
    """Matriz que lleva el panel (cuerpo y tapa) a su sitio en la cuna, en coordenadas del soporte."""
    a = math.radians(TILT)
    # Panel: x → −x (de frente, +X queda a la izquierda); y (arriba) → s; z (atrás) → t
    basis = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    shift = Matrix.Translation((0, -BOT_Y, SLOT_CLR / 2))  # canto de abajo en s = 0, holgura delante
    rot = Matrix.Rotation(-a, 4, "X")                       # ts → yz como en tilted()
    up = Matrix.Translation((0, 0, CR_Z0))
    # en basis+shift: (x, y, z) → (−x, z + c, y − BOT_Y): eje Y del soporte = t, eje Z = s
    return up @ rot @ basis @ shift


def print_pose(ob, kind):
    """Deja la pieza como se imprime: apoyada en z = 0 y centrada."""
    if kind == "tapa":   # cara de fuera abajo
        ob.data.transform(Matrix.Rotation(math.pi, 4, "X"))
    _, _, lo, hi = stats(ob)
    ob.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))


# ───────────────────────── principal ─────────────────────────
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    render_img = None
    if "--render" in argv:
        i = argv.index("--render") + 1
        render_img = argv[i] if i < len(argv) else str(OUT / "pantalla_demo.png")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0   # sin copias .blend1
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length, sc.unit_settings.length_unit = "METRIC", 0.001, "MILLIMETERS"

    c, t, s = cuerpo(), tapa(), soporte()

    # ── Comprobaciones ──
    ok = True
    for ob in (c, t, s):
        man, vol, lo, hi = stats(ob)
        size = hi - lo
        print(f"{ob.name:8} {size.x:6.1f} × {size.y:6.1f} × {size.z:5.1f} mm  {vol / 1000:6.1f} cm³  "
              f"{'estanca' if man else 'NO ESTANCA'}")
        ok &= man and vol > 0
    placa = prism("placa", rect(PCB_L, PCB_W, PX, PY), FRONT, PCB_BACK)
    v1 = overlap_volume(c, placa)
    v2 = overlap_volume(c, t)
    v3 = overlap_volume(t, placa)
    print(f"placa dentro del cuerpo: {v1:.2f} mm³ de choque; cuerpo/tapa: {v2:.2f}; tapa/placa: {v3:.2f}")
    ok &= v1 < 0.5 and v2 < 0.5 and v3 < 0.5
    bpy.data.objects.remove(placa)

    M = panel_to_stand()
    panel = c.copy(); panel.data = c.data.copy(); bpy.context.scene.collection.objects.link(panel)
    tp = t.copy(); tp.data = t.data.copy(); bpy.context.scene.collection.objects.link(tp)
    add(panel, tp)
    panel.data.transform(M)
    v4 = overlap_volume(panel, s)
    print(f"panel en la cuna: {v4:.2f} mm³ de choque")
    ok &= v4 < 0.5
    # Estabilidad: centro de masas del panel frente al triángulo de las patas
    bm = bmesh.new(); bm.from_mesh(panel.data)
    tot, cg = 0.0, Vector()
    for f in bm.faces:
        for i in range(1, len(f.verts) - 1):
            a, b, d = f.verts[0].co, f.verts[i].co, f.verts[i + 1].co
            v = a.dot(b.cross(d)) / 6
            tot += v; cg += v * (a + b + d) / 4
    bm.free()
    cg /= tot
    print(f"centro de masas del panel: y = {cg.y:.1f} mm (patas delanteras en y = {FOOT_FRONT[1]}, "
          f"trasera en y = {FOOT_REAR[1]}), altura {cg.z:.1f} mm")
    ok &= FOOT_FRONT[1] + 15 < cg.y < FOOT_REAR[1] - 30
    bpy.data.objects.remove(panel)

    # ── Exportar piezas ──
    for ob, kind in ((c, "cuerpo"), (t, "tapa"), (s, "soporte")):
        pr = ob.copy(); pr.data = ob.data.copy(); bpy.context.scene.collection.objects.link(pr)
        print_pose(pr, kind)
        for o in bpy.context.scene.objects:
            o.select_set(o is pr)
        bpy.context.view_layer.objects.active = pr
        bpy.ops.wm.stl_export(filepath=str(OUT / f"{kind}.stl"), export_selected_objects=True,
                              global_scale=1.0, apply_modifiers=True)
        bpy.data.objects.remove(pr)

    escena(c, t, s, M, render_img)
    bpy.context.scene.render.filepath = "//render.png"   # sin rutas absolutas dentro del .blend
    # Solo la escena y lo que usa (sin datos de la ventana, que guardan rutas de la máquina)
    blend = OUT / "carcasa_sobremesa.blend"
    blend.unlink(missing_ok=True)
    bpy.data.libraries.write(str(blend), {bpy.context.scene}, path_remap="RELATIVE", compress=True)
    print("TODO OK" if ok else "HAY PROBLEMAS")


def material(name, color, rough, metal=0.0, emit_img=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit_img:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(emit_img)
        nt.links.new(tex.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = 1.6
        p.inputs["Base Color"].default_value = (0, 0, 0, 1)
        p.inputs["Roughness"].default_value = 0.08
    return m


def escena(c, t, s, M, render_img):
    """Montaje para ver el conjunto en Blender (y renders si se pide)."""
    for ob in (c, t):
        ob.data.transform(M)
    negro = material("PLA negro mate", (0.012, 0.012, 0.014), 0.55)
    gris = material("PLA gris oscuro", (0.03, 0.03, 0.035), 0.6)
    for ob, m in ((c, negro), (t, negro), (s, gris)):
        ob.data.materials.clear()   # el booleano deja una ranura vacía
        ob.data.materials.append(m)
    # Cristal negro y pantalla (solo para ver el aspecto)
    glass = prism("cristal", rr(WIN_L + 1.4, WIN_W + 1.4, 1.0), FRONT, FRONT + 1.0)
    glass.data.transform(M)
    glass.data.materials.append(material("cristal", (0.0, 0.0, 0.0), 0.05))
    if render_img:
        bpy.ops.mesh.primitive_plane_add(size=1)
        scr = bpy.context.active_object
        scr.name = "pantalla"
        scr.scale = (WIN_L - 2 * WIN_MARGIN, WIN_W - 2 * WIN_MARGIN, 1)
        bpy.ops.object.transform_apply(scale=True)
        scr.data.transform(Matrix.Rotation(math.pi, 4, "Y"))   # mirando hacia −Z (la cara vista)
        scr.data.transform(Matrix.Translation((0, 0, FRONT - 0.05)))
        scr.data.transform(M)
        scr.data.materials.append(material("pantalla", (0, 0, 0), 0.1, emit_img=render_img))
        render(c)


def render(target):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
    sc.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("mundo"); sc.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.78, 0.8, 0.83, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, 0))
    mesa = bpy.context.active_object
    mesa.data.materials.append(material("mesa", (0.55, 0.42, 0.3), 0.45))
    for loc, energy, size in (((-350, -500, 600), 2.2e6, 600), ((500, -250, 300), 8e5, 400), ((0, 500, 500), 6e5, 500)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.active_object
        L.data.energy, L.data.size = energy, size
        L.rotation_euler = (Vector((0, 20, 60)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 60
    cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam_d.clip_start, cam_d.clip_end = 10, 10000
    for name, loc, tgt in (("render_frente.png", (-260, -560, 260), (0, 15, 62)),
                           ("render_lado.png", (-620, 40, 120), (0, 15, 55)),
                           ("render_detras.png", (300, 520, 300), (0, 20, 50))):
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(OUT / name)
        bpy.ops.render.render(write_still=True)


main()
