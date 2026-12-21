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
6. Vigila que todo lo que debería estar en la red funcione: los Tuya por su estado en Home Assistant
   y los "otros" (router, nodos WiFi, panel) por ping comprobando su MAC. Si alguno falta, lo busca
   por MAC en toda la red (nmap) y, si ha cambiado de IP, lo corrige. Si sigue sin aparecer pasados
   DOWN_AFTER segundos, avisa al móvil y deja una notificación en HA; cuando vuelve, avisa también.
   Publica sensor.aparatos_sen_conexion con los que faltan. Si la propia Pi no llega al router, no
   culpa a nadie: espera a que vuelva su red.

Ficheros (en /etc/tuya-ip-watch/):
  devices.privado.json  {"devices": {"mac": "device_id", ...}, "no_arp": ["mac", ...],
                         "otros": {"mac": {"nome": "Router", "ip": "10.0.0.1"}, ...}}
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
ENTITY_REG = Path("/opt/homeassistant/config/.storage/core.entity_registry")
ARP_SCRIPT = Path("/etc/network/if-up.d/arp-tuya")
STATUS = Path("/run/tuya-ip-watch.json")
HA = "http://127.0.0.1:8123/api"
IFACE = "wlan0"
SUBNET = "10.0.0.0/24"
NOTIFY = "mobile_app_o_meu_mobil"

CHECK_EVERY = 60        # s entre comprobaciones
MIN_SEEN = 3            # anuncios seguidos desde la misma IP antes de dar el cambio por bueno
STALE = 180             # s: un anuncio más viejo no cuenta
RETRY_AFTER = 300       # s antes de volver a intentar el mismo cambio si falló
DOWN_AFTER = 600        # s sin responder antes de avisar (los cortes de segundos no avisan)
SCAN_EVERY = 300        # s entre barridos de la red buscando por MAC a los que faltan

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
        if e.get("domain") != "tuya_local" or e.get("disabled_by"):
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


def ping(ip):
    """Dos intentos rápidos: el primero sale enseguida si el aparato está."""
    return any(subprocess.run(["ping", "-c", "1", "-W", "1", "-q", ip], capture_output=True).returncode == 0
               for _ in range(2))


def mac_at(ip):
    parts = neigh("show", ip, "dev", IFACE).split()
    return parts[parts.index("lladdr") + 1].lower() if "lladdr" in parts else None


def gateway():
    parts = subprocess.run(["ip", "-4", "route", "show", "default"], capture_output=True, text=True).stdout.split()
    return parts[parts.index("via") + 1] if "via" in parts else None


def scan_macs():
    """Barrido ARP de toda la red: MAC → IP de lo que contesta (los Tuya sin ARP no salen)."""
    out = subprocess.run(["nmap", "-sn", "-n", SUBNET], capture_output=True, text=True, timeout=120).stdout
    found, ip = {}, None
    for line in out.splitlines():
        if line.startswith("Nmap scan report for "):
            ip = line.split()[-1]
        elif line.startswith("MAC Address: ") and ip:
            found[line.split()[2].lower()] = ip
    return found


def entities_by_entry():
    """entry_id → entidades activas, del registro de entidades de HA."""
    out = {}
    for e in json.loads(ENTITY_REG.read_text())["data"]["entities"]:
        if e.get("config_entry_id") and not e.get("disabled_by"):
            out.setdefault(e["config_entry_id"], []).append(e["entity_id"])
    return out


def save_otros(otros):
    path = CONF_DIR / "devices.privado.json"
    conf = json.loads(path.read_text())
    conf["otros"] = otros
    path.write_text(json.dumps(conf, indent=1, ensure_ascii=False))


def ha_service(domain, service, data):
    try:
        ha_call("POST", f"/services/{domain}/{service}", data)
    except Exception as e:
        log.error("No se pudo llamar a %s.%s: %s", domain, service, e)


def vigilar(st, devices, otros, entries, now):
    """Comprueba que todo lo esperado responde, busca por MAC a los que faltan y avisa."""
    gw = gateway()
    if not gw or not ping(gw):
        # La que no tiene red es la Pi: no se culpa a los aparatos; los avisos pendientes vuelven a contar.
        log.warning("La Pi no llega al router; se salta la vigilancia")
        st["down"] = {m: t for m, t in st["down"].items() if m in st["avisados"]}
        return
    states = {s["entity_id"]: s["state"] for s in ha_call("GET", "/states")}
    ents = entities_by_entry()

    caidos = {}          # mac → (nombre, IP conocida, entry_id o None)
    for mac, did in devices.items():
        if did in entries:
            entry_id, title, host = entries[did]
            ids = ents.get(entry_id, [])
            if ids and all(states.get(e, "unavailable") == "unavailable" for e in ids):
                caidos[mac] = (title, host, entry_id)
    for mac, o in otros.items():
        if not (ping(o["ip"]) and mac_at(o["ip"]) == mac):
            caidos[mac] = (o["nome"], o["ip"], None)

    # Buscar por MAC (los que no contestan a ARP simplemente no aparecen en el barrido)
    buscar = list(caidos)
    if buscar and now - st["last_scan"] >= SCAN_EVERY:
        st["last_scan"] = now
        found = scan_macs()
        for mac in buscar:
            ip = found.get(mac)
            if not ip:
                continue
            nombre, old, entry_id = caidos[mac]
            if mac in otros:
                if ip != old:
                    log.warning("%s: cambió de %s a %s", nombre, old, ip)
                    otros[mac]["ip"] = ip
                    save_otros(otros)
                del caidos[mac]
            elif ip != old:
                log.warning("%s: encontrado por MAC en %s (HA lo tiene en %s); cambiando", nombre, ip, old)
                ok, err = change_host(entry_id, ip)
                log.warning("%s: %s", nombre, "IP actualizada" if ok else f"HA no aceptó {ip} ({err})")

    for mac, (nombre, ip, _) in caidos.items():
        if mac not in st["down"]:
            log.warning("%s (%s) no responde", nombre, ip)
            st["down"][mac] = now
        st["info"][mac] = (nombre, ip)
    vueltos = [m for m in st["down"] if m not in caidos]
    for mac in vueltos:
        del st["down"][mac]
        log.warning("%s vuelve a responder", st["info"][mac][0])

    nuevos = [m for m, t in st["down"].items() if now - t >= DOWN_AFTER and m not in st["avisados"]]
    if nuevos:
        nombres = [st["info"][m][0] for m in nuevos]
        desde = time.strftime("%H:%M", time.localtime(min(st["down"][m] for m in nuevos)))
        ha_service("notify", NOTIFY, {
            "title": "Aparato sen conexión" if len(nuevos) == 1 else "Aparatos sen conexión",
            "message": f"Non responde{'n' if len(nuevos) > 1 else ''} desde as {desde}: {', '.join(nombres)}."})
        for m in nuevos:
            nombre, ip = st["info"][m]
            ha_service("persistent_notification", "create", {
                "notification_id": "rede_" + m.replace(":", ""),
                "title": f"{nombre} sen conexión",
                "message": (f"Non responde desde as {time.strftime('%H:%M', time.localtime(st['down'][m]))}. "
                            f"Última IP coñecida: {ip}. Comproba que estea enchufado e con WiFi.")})
            st["avisados"].add(m)
    recuperados = [m for m in vueltos if m in st["avisados"]]
    if recuperados:
        ha_service("notify", NOTIFY, {
            "title": "Volveu a conexión",
            "message": "Xa responde: " + ", ".join(st["info"][m][0] for m in recuperados) + "."})
        for m in recuperados:
            ha_service("persistent_notification", "dismiss", {"notification_id": "rede_" + m.replace(":", "")})
            st["avisados"].discard(m)

    sin = sorted(st["info"][m][0] for m in st["avisados"])
    ha_call("POST", "/states/sensor.aparatos_sen_conexion", {
        "state": len(sin),
        "attributes": {"friendly_name": "Aparatos sen conexión", "icon": "mdi:lan-disconnect", "aparatos": sin}})


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    conf = json.loads((CONF_DIR / "devices.privado.json").read_text())
    devices = {m.lower(): d for m, d in conf["devices"].items()}
    no_arp = {m.lower() for m in conf.get("no_arp", [])}
    otros = {m.lower(): o for m, o in conf.get("otros", {}).items()}

    sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0800))
    sock.bind((IFACE, 0))
    sock.settimeout(1)
    seen = {}            # mac → [ip, veces seguidas, último anuncio]
    failed = {}          # (device_id, ip) → hora del último intento fallido
    next_check = time.time() + 20
    st = {"down": {}, "avisados": set(), "info": {}, "last_scan": 0}   # estado de la vigilancia
    log.info("Vigilando %d aparatos Tuya (%d sin ARP) y %d más", len(devices), len(no_arp), len(otros))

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
            continue
        try:
            vigilar(st, devices, otros, entries, now)
        except Exception as e:
            log.error("Vigilancia fallida: %s", e)


if __name__ == "__main__":
    main()
