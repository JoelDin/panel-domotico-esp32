#!/usr/bin/env python3
"""Vigilante de la cámara móvil (Galaxy J3 con IP Webcam), servicio en la Raspberry.

El móvil se enciende y se apaga a voluntad (se guarda semanas y se vuelve a encender en
cualquier sitio de la casa) y su IP la da el router por DHCP, así que puede cambiar. Este servicio:

1. Busca el móvil por su MAC: primero en la IP conocida (ping + MAC en la tabla ARP) y, si no
   está, por toda la red con nmap. Mientras está apagado prueba su última IP cada CHECK_EVERY s
   y barre la red cada SCAN_EVERY s, o al momento si alguien intenta ver la cámara.
2. Hace de puente fijo para Home Assistant: 127.0.0.1:8081 → <IP del móvil>:8080. La entrada de
   IP Webcam en HA apunta a 127.0.0.1:8081, así que nunca hay que cambiarla.
3. Sirve las fotos al panel en <IP de la Pi>:8082/shot.jpg con una caché: devuelve al momento la
   última foto (si tiene menos de FRESH s) y pide la siguiente al móvil por detrás. Con la pantalla
   apagada el móvil tarda 0,1-0,9 s en contestar, y el panel se quedaba parado esperando (la
   descarga de online_image bloquea). Usa el usuario y contraseña que manda el panel (la Pi no
   los guarda) y solo pide fotos al móvil mientras alguien las está mirando.
4. Publica en HA sensor.camara_movil_ip (IP del móvil o "unavailable") y sensor.camara_movil_url
   (la URL de la Pi para el panel; la IP de la Pi también puede cambiar).
5. Guarda la última IP en /etc/camara-movil/estado.json para arrancar rápido.

No avisa de nada cuando el móvil no está: estar apagado es lo normal cuando no se usa.

Ficheros (en /etc/camara-movil/):
  config.json   {"mac": "MAC-DO-MOBIL", "ip": "10.0.0.131"}
  estado.json   última IP en la que se vio (lo escribe el servicio)
El token de HA se lee de /etc/tuya-ip-watch/token (el mismo del vigilante de los Tuya).
"""
import asyncio
import json
import logging
import subprocess
import time
import urllib.request
from pathlib import Path

CONF_DIR = Path("/etc/camara-movil")
TOKEN = Path("/etc/tuya-ip-watch/token")
HA = "http://127.0.0.1:8123/api"
IFACE = "wlan0"
SUBNET = "10.0.0.0/24"
PORT = 8080              # IP Webcam en el móvil
PROXY = ("127.0.0.1", 8081)
FOTOS = ("0.0.0.0", 8082)  # fotos con caché para el panel
FRESH = 4.0              # s que vale una foto guardada
REFRESH_AFTER = 1.0      # s a partir de los que se pide una nueva por detrás

CHECK_EVERY = 30         # s entre comprobaciones de la IP conocida
SCAN_EVERY = 120         # s entre barridos de toda la red mientras no aparece
SCAN_MIN_GAP = 20        # s mínimos entre barridos (aunque los pida el puente)

log = logging.getLogger("camara-movil")


class Estado:
    def __init__(self, mac, ip):
        self.mac = mac
        self.ip = ip              # última IP conocida (aunque ahora no responda)
        self.online = False
        self.last_scan = 0.0
        self.published = {}       # sensor → (último valor publicado en HA, cuándo)
        self.foto = None          # (auth, bytes, hora) de la última foto buena
        self.pidiendo = None      # tarea que está pidiendo una foto al móvil
        self.pidiendo_auth = None # credenciales con las que se pidió (solo se comparte con ellas)
        self.wake = asyncio.Event()


def run(*cmd, timeout=10):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        return ""


def mac_at(ip):
    parts = run("ip", "neigh", "show", ip, "dev", IFACE).split()
    return parts[parts.index("lladdr") + 1].lower() if "lladdr" in parts else None


def esta_en(ip, mac):
    """¿Responde el móvil en esa IP? (ping y la MAC de la tabla ARP)."""
    for _ in range(2):
        if subprocess.run(["ping", "-c", "1", "-W", "1", "-q", ip], capture_output=True).returncode == 0:
            break
    return mac_at(ip) == mac


def buscar(mac):
    """Barrido ARP de toda la red; devuelve la IP de esa MAC o None."""
    out = run("nmap", "-sn", "-n", SUBNET, timeout=120)
    ip = None
    for line in out.splitlines():
        if line.startswith("Nmap scan report for "):
            ip = line.split()[-1]
        elif line.startswith("MAC Address: ") and ip and line.split()[2].lower() == mac:
            return ip
    return None


def ip_propia():
    for w in run("ip", "-4", "-o", "addr", "show", IFACE).split():
        if "/" in w and w[0].isdigit():
            return w.split("/")[0]
    return None


def publicar(st):
    ip_pi = ip_propia()
    estados = {
        "sensor.camara_movil_ip": (st.ip if st.online else "unavailable", {
            "friendly_name": "Cámara móbil IP", "icon": "mdi:ip-network", "mac": st.mac, "porto": PORT}),
        "sensor.camara_movil_url": (f"http://{ip_pi}:{FOTOS[1]}/shot.jpg" if ip_pi else "unavailable", {
            "friendly_name": "Cámara móbil URL para o panel", "icon": "mdi:link"}),
    }
    token = TOKEN.read_text().strip()
    for ent, (valor, attrs) in estados.items():
        prev = st.published.get(ent)
        # Se repite cada 5 min aunque no cambie: si HA se reinicia, el sensor vuelve enseguida
        if prev and prev[0] == valor and time.time() - prev[1] < 300:
            continue
        try:
            req = urllib.request.Request(
                HA + "/states/" + ent, method="POST",
                data=json.dumps({"state": valor, "attributes": attrs}).encode(),
                headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=15).close()
            st.published[ent] = (valor, time.time())
        except Exception as e:  # HA reiniciando: se reintenta en la próxima vuelta
            log.warning("No se pudo publicar %s en HA: %s", ent, e)


def guardar(st):
    (CONF_DIR / "estado.json").write_text(json.dumps({"ip": st.ip}))


async def comprobar(st, pedido):
    """pedido: alguien intentó ver la cámara y falló (barrer la red sin esperar a SCAN_EVERY)."""
    loop = asyncio.get_running_loop()
    if await loop.run_in_executor(None, esta_en, st.ip, st.mac):
        if not st.online:
            log.info("Cámara móbil conectada en %s", st.ip)
        st.online = True
        return
    if st.online:
        log.info("Cámara móbil sin respuesta en %s; buscándola", st.ip)
    st.online = False
    now = time.time()
    # La última IP se prueba siempre (es barato); el barrido de toda la red, cada SCAN_EVERY s
    # o enseguida si alguien está intentando ver la cámara
    if now - st.last_scan < (SCAN_MIN_GAP if pedido else SCAN_EVERY):
        return
    st.last_scan = now
    ip = await loop.run_in_executor(None, buscar, st.mac)
    if ip:
        if ip != st.ip:
            log.warning("Cámara móbil: cambió de %s a %s", st.ip, ip)
            st.ip = ip
            guardar(st)
        else:
            log.info("Cámara móbil conectada en %s", ip)
        st.online = True


async def vigilar(st):
    pedido = False
    while True:
        try:
            await comprobar(st, pedido)
            publicar(st)
        except Exception as e:      # nunca morir por un fallo puntual
            log.error("Comprobación fallida: %s", e)
        st.wake.clear()
        try:
            await asyncio.wait_for(st.wake.wait(), CHECK_EVERY)
            pedido = True
        except asyncio.TimeoutError:
            pedido = False


async def tubo(r, w):
    try:
        while data := await r.read(65536):
            w.write(data)
            await w.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass


def puente(st):
    async def cliente(r_cli, w_cli):
        try:
            r_cam, w_cam = await asyncio.wait_for(asyncio.open_connection(st.ip, PORT), 3)
        except (OSError, asyncio.TimeoutError):
            # El móvil no está donde creíamos: que el vigilante lo busque ya
            st.wake.set()
            w_cli.close()
            return
        await asyncio.gather(tubo(r_cli, w_cam), tubo(r_cam, w_cli))
    return cliente


async def pedir_foto(st, auth):
    """GET /shot.jpg al móvil. Devuelve (código, cuerpo); guarda la foto si es buena."""
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection(st.ip, PORT), 3)
    except (OSError, asyncio.TimeoutError):
        st.wake.set()
        return 503, b""
    try:
        cab = f"GET /shot.jpg HTTP/1.0\r\nHost: {st.ip}:{PORT}\r\n"
        if auth:
            cab += f"Authorization: {auth}\r\n"
        w.write((cab + "Connection: close\r\n\r\n").encode())
        await w.drain()
        cabecera = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 8)
        codigo = int(cabecera.split(b" ", 2)[1])
        largo = next((int(l.split(b":", 1)[1]) for l in cabecera.split(b"\r\n")
                      if l.lower().startswith(b"content-length:")), None)
        # El móvil no siempre cierra la conexión (p. ej. tras un 401): leer lo que dice que manda
        cuerpo = await asyncio.wait_for(r.readexactly(largo) if largo is not None else r.read(), 8)
    except (OSError, asyncio.TimeoutError):
        return 504, b""
    except (IndexError, ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
        return 502, b""
    finally:
        w.close()
    if codigo == 200 and cuerpo:
        st.foto = (auth, cuerpo, time.time())
    return codigo, cuerpo


def fotos(st):
    async def cliente(r, w):
        try:
            peticion = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 5)
            lineas = peticion.decode("latin-1").split("\r\n")
            ruta = lineas[0].split(" ")[1] if len(lineas[0].split(" ")) > 1 else ""
            auth = next((l.split(":", 1)[1].strip() for l in lineas[1:]
                         if l.lower().startswith("authorization:")), "")
            if ruta.split("?")[0] != "/shot.jpg":
                codigo, cuerpo = 404, b""
            else:
                f = st.foto
                edad = time.time() - f[2] if f and f[0] == auth else None
                if edad is not None and edad < FRESH:
                    codigo, cuerpo = 200, f[1]
                    if edad > REFRESH_AFTER and not (st.pidiendo and not st.pidiendo.done()):
                        st.pidiendo = asyncio.create_task(pedir_foto(st, auth))
                        st.pidiendo_auth = auth
                else:
                    if not (st.pidiendo and not st.pidiendo.done() and st.pidiendo_auth == auth):
                        st.pidiendo = asyncio.create_task(pedir_foto(st, auth))
                        st.pidiendo_auth = auth
                    codigo, cuerpo = await asyncio.shield(st.pidiendo)
            razon = {200: "OK", 401: "Unauthorized", 404: "Not Found"}.get(codigo, "Error")
            tipo = "image/jpeg" if codigo == 200 else "text/plain"
            w.write(f"HTTP/1.1 {codigo} {razon}\r\nContent-Type: {tipo}\r\n"
                    f"Content-Length: {len(cuerpo)}\r\nCache-Control: no-store\r\n"
                    f"Connection: close\r\n\r\n".encode() + cuerpo)
            await w.drain()
        except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            w.close()
    return cliente


async def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    conf = json.loads((CONF_DIR / "config.json").read_text())
    ip = conf["ip"]
    try:
        ip = json.loads((CONF_DIR / "estado.json").read_text())["ip"]
    except (OSError, ValueError, KeyError):
        pass
    st = Estado(conf["mac"].lower(), ip)
    server = await asyncio.start_server(puente(st), *PROXY)
    server_fotos = await asyncio.start_server(fotos(st), *FOTOS)
    log.info("Vigilando la cámara móbil %s (última IP %s); puente en %s:%d, fotos en %s:%d",
             st.mac, st.ip, *PROXY, *FOTOS)
    async with server, server_fotos:
        await vigilar(st)


if __name__ == "__main__":
    asyncio.run(main())
