#!/usr/bin/env python3
"""Vixía da calefacción REHAU: comproba cada 5 min (rehau-vixia.timer) que toda a cadea funciona
(móbil por ADB → app REHAU → servizo rehau-adb → 127.0.0.1:8085/state → Home Assistant) e arranxa o que poida.

Comprobacións:
- o móbil está conectado por ADB ("device"), coa pantalla acendida e a app REHAU diante;
- o servizo rehau-adb está activo e /state dá ok, sen erro, cunha lectura de hai menos de MAX_IDADE s,
  con zonas e temperaturas con sentido;
- HA ten o mesmo dato (sensor.calefaccion_datos) que serve o servizo;
- batería: que estea cargando (se se desenchufa, o móbil apágase en horas).

Arranxos, de menos a máis, un por pasada mentres siga fallando (así nunca entra en bucle):
  1. pantalla sempre acendida con USB (`svc power stayon usb`) e abrir a app;
  2. reiniciar rehau-adb;
  3. reiniciar o servidor ADB (e rehau-adb, que o arrinca);
  4. desconectar e volver conectar o USB do móbil por software (sysfs `authorized`).
Despois do 4, volve empezar polo 2 pero só unha vez por hora.
Se o problema non se arranxa só (móbil desenchufado do cargador…), non fai nada máis que avisar.

Publica en HA sensor.calefaccion_vixia: "ok", "arranxando" (fallou unha vez e xa intentou arranxalo)
ou "fallo" (dúas pasadas seguidas mal), cos problemas en atributos. A automatización de
packages/calefaccion.yaml avisa no móbil só cando cambia a "fallo" e cando se recupera.
Estado entre pasadas en /var/lib/rehau-vixia/estado.json. O token de HA: /etc/tuya-ip-watch/token.
"""
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

PKG = "com.rehau.neasmart2"
ESTADO = Path("/var/lib/rehau-vixia/estado.json")
TOKEN = Path("/etc/tuya-ip-watch/token")
HA = "http://127.0.0.1:8123/api"
STATE_URL = "http://127.0.0.1:8085/state"
USUARIO_ADB = "dietpi"      # o mesmo usuario que rehau-adb, para non deixar un servidor ADB de root
MAX_IDADE = 300             # o servizo le cada ~65 s; reinicia a app cada 10 min (esa lectura tarda máis)
PASOS_SEGUIDOS = 4          # pasadas seguidas con arranxos antes de pasar a un por hora
CADA_HORA = 12              # pasadas de 5 min


def run(*cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "tempo esgotado"


def servidor_adb():
    """O servidor ADB tena que arrincar rehau-adb: un arrincado desde aquí morrería ao acabar esta pasada."""
    return ":5037 " in run("ss", "-ltnH", "sport = :5037")[1]


def adb(*args, timeout=20):
    if args != ("kill-server",) and not servidor_adb():
        return "sen servidor ADB"
    return run("setpriv", f"--reuid={USUARIO_ADB}", f"--regid={USUARIO_ADB}", "--init-groups",
               "--reset-env", "adb", *args, timeout=timeout)[1]


def sh(cmd):
    return adb("shell", cmd)


def ler_json(url, headers=None, timeout=10):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def token():
    try:
        return TOKEN.read_text().strip()
    except OSError:
        return None


# ---------------------------------------------------------------- comprobacións

def comprobar():
    """Devolve (problemas, avisos, info). problemas: listas de (tipo, texto)."""
    prob, avisos, info = [], [], {}

    est = adb("get-state")
    movil = est == "device"
    if not movil:
        prob.append(("adb", f"o móbil non responde por ADB ({est or 'sen saída'})"))
    else:
        if "mWakefulness=Awake" not in sh("dumpsys power | grep mWakefulness="):
            prob.append(("app", "pantalla do móbil apagada"))
        if PKG not in sh("dumpsys window | grep mCurrentFocus"):
            avisos.append("a app REHAU non está diante")
        bat = sh("dumpsys battery")
        val = dict(l.strip().split(": ", 1) for l in bat.splitlines() if ": " in l)
        nivel = int(val.get("level", "0") or 0)
        cargando = val.get("USB powered") == "true" or val.get("AC powered") == "true"
        info["bateria"] = nivel
        info["cargando"] = cargando
        temp_bat = int(val.get("temperature", "0") or 0) / 10
        info["temperatura_bateria"] = temp_bat
        if not cargando:
            (prob.append(("carga", f"o móbil non está cargando ({nivel} %)")) if nivel < 30
             else avisos.append(f"o móbil non está cargando ({nivel} %)"))
        if temp_bat > 45:
            avisos.append(f"batería quente ({temp_bat:.0f} °C)")

    servizo = run("systemctl", "is-active", "rehau-adb")[1]
    if servizo != "active":
        prob.append(("servizo", f"rehau-adb non está activo ({servizo})"))
        return prob, avisos, info

    try:
        st = ler_json(STATE_URL)
    except Exception as e:  # noqa: BLE001
        prob.append(("servizo", f"rehau-adb non contesta: {e}"))
        return prob, avisos, info

    info["lectura"] = st.get("updated")
    idade = None
    if st.get("updated"):
        idade = time.time() - datetime.strptime(st["updated"], "%Y-%m-%dT%H:%M:%S%z").timestamp()
        info["idade_s"] = round(idade)
    if not st.get("ok") or idade is None or idade > MAX_IDADE:
        prob.append(("datos", f"sen lecturas boas desde {st.get('updated') or 'o arranque'}"
                              + (f" ({st['error']})" if st.get("error") else "")))
    elif st.get("error"):
        avisos.append(f"última lectura fallou: {st['error']}")

    zonas = st.get("zones") or {}
    info["zonas"] = len(zonas)
    if not zonas:
        prob.append(("datos", "sen zonas"))
    for nome, z in zonas.items():
        t = z.get("temp")
        if not isinstance(t, (int, float)) or not 3 <= t <= 35:
            prob.append(("datos", f"temperatura rara en {nome}: {t}"))
    fora = st.get("outside")
    if fora is not None and not -25 <= fora <= 50:
        prob.append(("datos", f"temperatura exterior rara: {fora}"))

    tk = token()
    if tk and st.get("updated") and idade is not None and idade > 150:
        try:
            ha = ler_json(f"{HA}/states/sensor.calefaccion_datos", {"Authorization": "Bearer " + tk})
            if ha.get("state") != st["updated"]:
                avisos.append(f"HA non colle os datos (ten {ha.get('state')})")
        except Exception as e:  # noqa: BLE001
            avisos.append(f"non se puido ver HA: {e}")
    return prob, avisos, info


# ---------------------------------------------------------------- arranxos

def reset_usb():
    """Desautoriza e volve autorizar o dispositivo USB do móbil (como desenchufalo e enchufalo)."""
    serie = adb("get-serialno")
    for d in Path("/sys/bus/usb/devices").iterdir():
        f = d / "serial"
        try:
            if f.exists() and f.read_text().strip() == serie and serie:
                (d / "authorized").write_text("0")
                time.sleep(3)
                (d / "authorized").write_text("1")
                return "USB do móbil reconectado"
        except OSError as e:
            return f"non se puido reconectar o USB: {e}"
    # sen número de serie (o móbil non se ve): reconectar todos os USB de clase "vendor" con ADB
    feitos = 0
    for d in Path("/sys/bus/usb/devices").iterdir():
        try:
            if (d / "product").exists() and any(
                    (i / "bInterfaceClass").read_text().strip() == "ff"
                    and (i / "bInterfaceSubClass").read_text().strip() == "42"
                    for i in d.glob(d.name + ":*")):
                (d / "authorized").write_text("0")
                time.sleep(3)
                (d / "authorized").write_text("1")
                feitos += 1
        except OSError:
            pass
    return f"reconectados {feitos} USB con ADB"


def arranxar(paso):
    if paso == 1:
        sh("svc power stayon usb")
        sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1")
        return "pantalla acendida e app aberta"
    if paso == 2:
        run("systemctl", "restart", "rehau-adb")
        return "rehau-adb reiniciado"
    if paso == 3:
        adb("kill-server")
        run("systemctl", "restart", "rehau-adb")
        return "servidor ADB e rehau-adb reiniciados"
    msg = reset_usb()
    time.sleep(5)
    run("systemctl", "restart", "rehau-adb")
    return msg + " e rehau-adb reiniciado"


def paso_para(fallos, tipos):
    """Que arranxo toca na pasada número `fallos` (1, 2, …) dun fallo seguido. None = non facer nada."""
    if tipos <= {"carga"}:
        return None                                  # isto só se arranxa enchufando o móbil
    if fallos <= PASOS_SEGUIDOS:
        paso = fallos
    elif (fallos - PASOS_SEGUIDOS) % CADA_HORA == 0:
        paso = 2 + ((fallos - PASOS_SEGUIDOS) // CADA_HORA - 1) % 3
    else:
        return None
    if "adb" in tipos:
        paso = max(paso, 3)                          # sen ADB non vale abrir a app nin reiniciar só o servizo
    elif "servizo" in tipos and paso == 1:
        paso = 2
    return paso


# ---------------------------------------------------------------- principal

def publicar(estado, prob, avisos, info, arranxo):
    tk = token()
    if not tk:
        return
    attrs = {"friendly_name": "Calefacción vixía", "icon": "mdi:shield-check" if estado == "ok" else "mdi:alert",
             "problemas": [t for _, t in prob], "avisos": avisos, "arranxo": arranxo,
             "comprobado": datetime.now().astimezone().isoformat(timespec="seconds"), **info}
    body = json.dumps({"state": estado, "attributes": attrs}).encode()
    req = urllib.request.Request(f"{HA}/states/sensor.calefaccion_vixia", data=body, method="POST",
                                 headers={"Authorization": "Bearer " + tk, "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:  # noqa: BLE001
        print("non se puido publicar en HA:", e)


def main():
    try:
        mem = json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        mem = {}
    fallos = mem.get("fallos", 0)
    arranxo = mem.get("arranxo")

    prob, avisos, info = comprobar()
    if prob:
        fallos += 1
        paso = paso_para(fallos, {t for t, _ in prob})
        estado = "arranxando" if fallos == 1 else "fallo"
        if paso:
            arranxo = f"{datetime.now():%H:%M} paso {paso}: {arranxar(paso)}"
        print(f"MAL ({fallos}ª): " + "; ".join(t for _, t in prob) + (f" → {arranxo}" if paso else ""))
    else:
        if fallos:
            print(f"recuperado despois de {fallos} pasada(s) mal" + (f"; último arranxo: {arranxo}" if arranxo else ""))
        fallos, estado = 0, "ok"
        print(f"ok: lectura {info.get('lectura')} ({info.get('idade_s')} s), {info.get('zonas')} zonas, "
              f"batería {info.get('bateria')} %" + (" · " + "; ".join(avisos) if avisos else ""))

    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps({"fallos": fallos, "arranxo": arranxo, "estado": estado}))
    publicar(estado, prob, avisos, info, arranxo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
