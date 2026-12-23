#!/usr/bin/env python3
"""Lee a calefacción REHAU NEA SMART 2.0 desde a app oficial dun móbil Android conectado
por USB á Raspberry (ADB), e serve os datos en JSON a Home Assistant.

- Lectura: árbol de accesibilidade da pantalla da app (é un WebView, pero expón os textos) con uiautomator2
  (no venv /opt/rehau-adb/venv). `uiautomator dump` xa non vale desde o WebView 159 (17/12/2026): o WebView
  non para de mandar eventos e o dump falla con "could not get idle state"; uiautomator2 le sen agardar a
  que a pantalla estea quieta. Se uiautomator2 non está ou falla, próbase o dump de sempre.
- Cada REFRESH_S reinicia a app para que volva cargar os datos da nube de REHAU.
- GET  http://127.0.0.1:8085/state   → {"ok", "updated", "outside", "zones": {nome: {...}}}
- POST http://127.0.0.1:8085/set?zone=Bajo&temp=21.5  → cambia a consigna (pulsa −/+ na app).
  Precisa en MIUI "Depuración USB (configuración de seguridad)" activada.
"""
import json
import re
import subprocess
import threading
import time
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PKG = "com.rehau.neasmart2"
PORT = 8085
POLL_S = 60          # lectura da pantalla
REFRESH_S = 600      # reinicio da app para refrescar datos
STALE_S = 900        # sen lecturas boas en tanto tempo → ok = false
STEP = 0.5

lock = threading.Lock()
state = {"ok": False, "updated": None, "error": "aínda sen ler", "outside": None, "zones": {}}
last_restart = 0.0


def adb(*args, timeout=30):
    r = subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout


def sh(cmd, timeout=30):
    return adb("shell", cmd, timeout=timeout)


def focused():
    return PKG in sh("dumpsys window | grep mCurrentFocus")


def awake():
    return "mWakefulness=Awake" in sh("dumpsys power | grep mWakefulness=")


def start_app(force=False):
    global last_restart
    if force:
        sh(f"am force-stop {PKG}")
    sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1")
    last_restart = time.time()
    time.sleep(8)


_u2 = None


def hierarchy():
    """XML da pantalla: uiautomator2 (non agarda a que estea quieta) ou, se falla, `uiautomator dump`."""
    global _u2
    try:
        import uiautomator2
        if _u2 is None:
            _u2 = uiautomator2.connect(adb("get-serialno").strip() or None)
        return _u2.dump_hierarchy(compressed=False)
    except Exception as e:  # noqa: BLE001  (sen uiautomator2, móbil desconectado, servidor do móbil caído…)
        print("uiautomator2 non dispoñible, probo uiautomator dump:", e, flush=True)
        _u2 = None
        return adb("exec-out", "uiautomator", "dump", "/dev/tty")


def dump():
    """Nodos da app en orde: (texto, clicable, (x, y) centro)."""
    raw = hierarchy()
    i = raw.find("<?xml")
    j = raw.rfind("</hierarchy>")
    if i < 0 or j < 0:
        return []
    root = ET.fromstring(raw[i:j + len("</hierarchy>")])
    out = []
    for n in root.iter("node"):
        if n.get("package") != PKG:
            continue
        a, b, c, d = map(int, re.findall(r"\d+", n.get("bounds", "[0,0][0,0]")))
        out.append((n.get("text") or "", n.get("clickable") == "true", ((a + c) // 2, (b + d) // 2)))
    return out


TEMP = re.compile(r"^(-?\d+(?:\.\d)?)°$")
SET = re.compile(r"^(\d+(?:\.\d)?)$")


def parse(nodes, scrolled=False):
    """Pantalla principal: 'Zone N', despois por zona nome, temperatura e consigna (ou --.-).
    scrolled: a lista está desprazada e 'Zone N' pode non verse (empézase xa dentro das zonas)."""
    texts = [(t.strip(), xy) for t, _, xy in nodes]
    outside = None
    for t, _ in texts:
        m = re.match(r"^(-?\d+(?:\.\d)?)°C$", t)
        if m:
            outside = float(m.group(1))
            break
    zones, cur, in_zones = {}, None, scrolled
    glyphs = [t for t, _ in texts if t and all(0xE000 <= ord(ch) <= 0xF8FF for ch in t)]
    for k, (t, xy) in enumerate(texts):
        if re.match(r"^Zone \d+$", t):
            in_zones = True
            continue
        if not in_zones or not t:
            continue
        if t in ("Activate Absence Mode", "Energy Level"):
            break
        if all(0xE000 <= ord(ch) <= 0xF8FF for ch in t):
            if cur is not None and "minus" in cur and "plus" not in cur and xy != (0, 0):
                cur["plus"] = xy
            elif cur is not None and xy != (0, 0) and "temp" in cur and "target" not in cur:
                cur["minus"] = xy
            continue
        m = TEMP.match(t)
        if m and cur is not None and "temp" not in cur:
            cur["temp"] = float(m.group(1))
            continue
        if cur is not None and "temp" in cur and "target" not in cur and (t == "--.-" or SET.match(t)):
            cur["target"] = None if t == "--.-" else float(t)
            cur["target_xy"] = xy
            continue
        cur = {"name": t, "name_xy": xy}
        zones[t] = cur
    return outside, zones, glyphs


_swipe_blocked_until = 0.0


def zones_below():
    """O WebView 159 só expón as zonas que están en pantalla: baixa a lista, le as que faltan e volve arriba.
    Desprazar precisa en MIUI "Depuración USB (configuración de seguridade)"; sen ela, devolve {} e non o
    volve intentar ata dentro dunha hora."""
    global _swipe_blocked_until
    if time.time() < _swipe_blocked_until:
        return {}
    out = sh("input swipe 540 1600 540 800 300")
    if "INJECT_EVENTS" in out or "SecurityException" in out:
        _swipe_blocked_until = time.time() + 3600
        print("MIUI non deixa desprazar a app: só se len as zonas que se ven", flush=True)
        return {}
    time.sleep(1.5)
    try:
        _, zones, _ = parse(dump(), scrolled=True)
    finally:
        sh("input swipe 540 800 540 1600 300")   # arriba outra vez (no principio, tirar refresca)
    return {n: z for n, z in zones.items() if "temp" in z}


def read_once():
    if not adb("get-state").strip() == "device":
        raise RuntimeError("móbil non conectado por ADB")
    if not awake():
        sh("input keyevent 224")       # espertar (precisa permiso de seguridade en MIUI)
        time.sleep(1)
    if time.time() - last_restart > REFRESH_S or not focused():
        start_app(force=True)
    nodes = dump()
    outside, zones, glyphs = parse(nodes)
    if not zones:
        time.sleep(5)
        outside, zones, glyphs = parse(dump())
    if not zones:
        raise RuntimeError("non se atopan zonas na pantalla da app")
    for n, z in zones_below().items():
        zones.setdefault(n, z)
    return outside, zones, glyphs


def loop():
    while True:
        try:
            outside, zones, glyphs = read_once()
            with lock:
                state.update(ok=True, error=None, updated=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                             outside=outside,
                             zones={n: {"temp": z.get("temp"), "target": z.get("target")} for n, z in zones.items()},
                             _raw=zones, _t=time.time())
        except Exception as e:  # noqa: BLE001
            with lock:
                state["error"] = str(e)
                if time.time() - state.get("_t", 0) > STALE_S:
                    state["ok"] = False
        time.sleep(POLL_S)


def set_target(zone, temp):
    """Pulsa − ou + na fila da zona ata chegar á consigna pedida."""
    with lock:
        z = state.get("_raw", {}).get(zone)
    if not z or z.get("target") is None:
        raise ValueError(f"a zona {zone!r} non ten consigna editable")
    if not focused():
        start_app()
    for _ in range(40):
        _, zones, _ = parse(dump())
        z = zones.get(zone)
        if not z or z.get("target") is None or "minus" not in z or "plus" not in z:
            raise RuntimeError(f"a zona {zone!r} non está visible na pantalla")
        diff = round((temp - z["target"]) / STEP)
        if diff == 0:
            return z["target"]
        x, y = z["plus"] if diff > 0 else z["minus"]
        out = sh(f"input tap {x} {y}")
        if "INJECT_EVENTS" in out or "SecurityException" in out:
            raise PermissionError("MIUI bloquea as pulsacións: activa 'Depuración USB (configuración de seguridad)'")
        time.sleep(0.6)
    raise RuntimeError("non se chegou á consigna")


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlparse(self.path).path != "/state":
            return self._send(404, {"error": "not found"})
        with lock:
            pub = {k: v for k, v in state.items() if not k.startswith("_")}
        self._send(200, pub)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/set":
            return self._send(404, {"error": "not found"})
        q = parse_qs(u.query)
        try:
            zone, temp = q["zone"][0], float(q["temp"][0])
            if not 5 <= temp <= 30:
                raise ValueError("temperatura fóra de rango (5–30)")
            got = set_target(zone, temp)
            self._send(200, {"ok": True, "zone": zone, "target": got})
        except Exception as e:  # noqa: BLE001
            self._send(400, {"ok": False, "error": str(e)})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
