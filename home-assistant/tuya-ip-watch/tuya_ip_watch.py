#!/usr/bin/env python3
"""Vigilante de IP de los aparatos Tuya (servicio en la Raspberry, fuera del contenedor de HA).

Cada aparato Tuya anuncia por difusión (UDP 6666/6667) cada pocos segundos. En la cabecera de ese
anuncio van, en claro, su MAC y la IP que tiene ahora. Este servicio:

1. Escucha esos anuncios en crudo (AF_PACKET), sin abrir ningún puerto: no choca con Home Assistant.
2. Con la tabla MAC → device_id de devices.privado.json, sabe qué aparato es cada anuncio.
3. Si un aparato anuncia desde una IP distinta de la que tiene configurada Tuya Local, se la cambia
   en Home Assistant con el asistente de opciones y recarga el aparato. Tuya Local prueba la conexión
   con la clave antes de guardar, así que nunca puede quedar apuntando a otro aparato.
4. Mantiene las entradas ARP fijas de los aparatos que no responden a ARP ("no_arp") y reescribe
   /etc/network/if-up.d/arp-tuya para que el arranque use siempre las IP buenas.
5. Si un aparato anuncia pero no responde a ARP (entrada INCOMPLETE/FAILED), lo añade solo a "no_arp"
   y lo guarda en devices.privado.json.

Ficheros (en /etc/tuya-ip-watch/):
  devices.privado.json  {"devices": {"mac": "device_id", ...}, "no_arp": ["mac", ...]}
  token                 token de larga duración de Home Assistant (chmod 600)
"""
import json
import logging
import os
import socket
import struct
import subprocess
import time
import urllib.request
from pathlib import Path

CONF_DIR = Path("/etc/tuya-ip-watch")
ENTRIES = Path("/opt/homeassistant/config/.storage/core.config_entries")
ARP_SCRIPT = Path("/etc/network/if-up.d/arp-tuya")
STATUS = Path("/run/tuya-ip-watch.json")
HA = "http://127.0.0.1:8123/api"
IFACE = "wlan0"

CHECK_EVERY = 60        # s entre comprobaciones
MIN_SEEN = 3            # anuncios seguidos desde la misma IP antes de dar el cambio por bueno
STALE = 180             # s: un anuncio más viejo no cuenta
RETRY_AFTER = 300       # s antes de volver a intentar el mismo cambio si falló

log = logging.getLogger("tuya-ip-watch")


def ha_call(method, path, data=None):
    token = (CONF_DIR / "token").read_text().strip()
    req = urllib.request.Request(
        HA + path, method=method, data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def tuya_entries():
    """device_id → (entry_id, título, host configurado) de las entradas de Tuya Local."""
    data = json.loads(ENTRIES.read_text())["data"]["entries"]
    out = {}
    for e in data:
        if e.get("domain") != "tuya_local":
            continue
        did = e["data"].get("device_id")
        host = (e.get("options") or {}).get("host") or e["data"].get("host")
        if did:
            out[did] = (e["entry_id"], e["title"], host)
    return out


def change_host(entry_id, ip):
    """Cambia la IP con el asistente de opciones (valida con la clave) y recarga la entrada."""
    flow = ha_call("POST", "/config/config_entries/options/flow", {"handler": entry_id})
    values = {f["name"]: f["default"] for f in flow.get("data_schema", []) if "default" in f}
    values["host"] = ip
    res = ha_call("POST", f"/config/config_entries/options/flow/{flow['flow_id']}", values)
    if res.get("type") != "create_entry":
        # Cerrar el asistente que ha quedado abierto con error
        try:
            ha_call("DELETE", f"/config/config_entries/options/flow/{flow['flow_id']}")
        except Exception:
            pass
        return False, res.get("errors")
    ha_call("POST", f"/config/config_entries/entry/{entry_id}/reload")
    return True, None


def neigh(*args):
    return subprocess.run(["ip", "neigh", *args], capture_output=True, text=True).stdout


def detect_no_arp(ip_of, devices, no_arp):
    """Aparatos conocidos que anuncian pero no contestan a ARP → a la lista no_arp (y al archivo)."""
    found = []
    for mac, ip in ip_of.items():
        if mac not in devices or mac in no_arp:
            continue
        subprocess.run(["ping", "-c", "1", "-W", "1", ip], capture_output=True)
        state = neigh("show", ip, "dev", IFACE)
        if "INCOMPLETE" in state or "FAILED" in state:
            found.append(mac)
    if found:
        no_arp.update(found)
        path = CONF_DIR / "devices.privado.json"
        conf = json.loads(path.read_text())
        conf["no_arp"] = sorted(no_arp)
        path.write_text(json.dumps(conf, indent=1))
        log.warning("No responden a ARP, se les pone entrada fija: %s", ", ".join(found))


def fix_arp(ip_of, no_arp):
    """Entradas ARP fijas: la IP actual de cada MAC sin ARP, y ninguna entrada fija obsoleta."""
    changed = False
    owner = {i: m for m, i in ip_of.items()}   # IP → MAC que se anuncia ahora desde ella
    for line in neigh("show", "dev", IFACE, "nud", "permanent").splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1] == "lladdr":
            ip, mac = parts[0], parts[2].lower()
            moved = mac in no_arp and ip_of.get(mac) not in (None, ip)
            taken = owner.get(ip) not in (None, mac)
            if moved or taken:
                neigh("del", ip, "dev", IFACE)
                log.warning("ARP: borrada la entrada fija obsoleta %s → %s", ip, mac)
                changed = True
    current = neigh("show", "dev", IFACE)
    for mac in no_arp:
        ip = ip_of.get(mac)
        if ip and f"{ip} lladdr {mac} PERMANENT" not in current:
            neigh("replace", ip, "lladdr", mac, "dev", IFACE, "nud", "permanent")
            log.warning("ARP: entrada fija %s → %s", ip, mac)
            changed = True
    if changed or not ARP_SCRIPT.exists():
        lines = ["#!/bin/sh",
                 "# GENERADO por tuya-ip-watch: entradas ARP fijas para aparatos Tuya que no responden a ARP.",
                 "# Se reescribe solo cuando cambian de IP.",
                 '[ "$IFACE" = wlan0 ] || exit 0']
        lines += [f"ip neigh replace {ip_of[m]} lladdr {m} dev wlan0 nud permanent" for m in sorted(no_arp) if m in ip_of]
        ARP_SCRIPT.write_text("\n".join(lines) + "\n")
        ARP_SCRIPT.chmod(0o755)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    conf = json.loads((CONF_DIR / "devices.privado.json").read_text())
    devices = {m.lower(): d for m, d in conf["devices"].items()}
    no_arp = {m.lower() for m in conf.get("no_arp", [])}

    sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0800))
    sock.bind((IFACE, 0))
    sock.settimeout(1)
    seen = {}            # mac → [ip, veces seguidas, último anuncio]
    failed = {}          # (device_id, ip) → hora del último intento fallido
    next_check = time.time() + 20
    log.info("Vigilando %d aparatos (%d sin ARP)", len(devices), len(no_arp))

    while True:
        try:
            f = sock.recv(2048)
        except socket.timeout:
            f = None
        except OSError as e:     # WiFi caída: esperar y volver a abrir el socket
            log.warning("Red no disponible (%s); reintentando", e)
            time.sleep(10)
            try:
                sock.close()
                sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0800))
                sock.bind((IFACE, 0))
                sock.settimeout(1)
            except OSError:
                pass
            continue
        if f and len(f) >= 42 and f[12:14] == b"\x08\x00" and f[23] == 17:
            ihl = (f[14] & 15) * 4
            dport = struct.unpack("!H", f[14 + ihl + 2:14 + ihl + 4])[0]
            if dport in (6666, 6667):
                mac = ":".join(f"{b:02x}" for b in f[6:12])
                ip = socket.inet_ntoa(f[26:30])
                prev = seen.get(mac)
                seen[mac] = [ip, (prev[1] + 1) if prev and prev[0] == ip else 1, time.time()]

        now = time.time()
        if now < next_check:
            continue
        next_check = now + CHECK_EVERY
        try:
            ip_of = {m: v[0] for m, v in seen.items() if now - v[2] < STALE and v[1] >= MIN_SEEN}
            detect_no_arp(ip_of, devices, no_arp)
            fix_arp(ip_of, no_arp)
            entries = tuya_entries()
            for mac, did in devices.items():
                ip = ip_of.get(mac)
                if not ip or did not in entries:
                    continue
                entry_id, title, host = entries[did]
                if ip == host or now - failed.get((did, ip), 0) < RETRY_AFTER:
                    continue
                log.warning("%s: anuncia desde %s pero HA la tiene en %s; cambiando", title, ip, host)
                ok, err = change_host(entry_id, ip)
                if ok:
                    log.warning("%s: IP actualizada a %s", title, ip)
                else:
                    failed[(did, ip)] = now
                    log.error("%s: HA no aceptó %s (%s)", title, ip, err)
            STATUS.write_text(json.dumps({m: {"ip": v[0], "veces": v[1], "hace_s": int(now - v[2])}
                                          for m, v in sorted(seen.items())}, indent=1))
        except Exception as e:  # nunca morir por un fallo puntual (HA reiniciando, etc.)
            log.error("Comprobación fallida: %s", e)


if __name__ == "__main__":
    main()
