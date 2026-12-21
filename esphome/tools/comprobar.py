#!/usr/bin/env python3
"""Comprueba que la configuración del panel no vuelve a llenarse de valores escritos a mano.

Uso:  python3 tools/comprobar.py      (sale con código 1 si encuentra algún problema)

- Colores: ningún 0xRRGGBB fuera de palette.yaml (en el YAML y en panel_helpers.h); todo panel::pal::X
  que use el C++ está declarado en el header y se asigna en palette.yaml.
- Aparatos (devices.yaml): índices de luces y persianas únicos y seguidos (0, 1, 2…), y cada persiana con su
  entidad y nombre.
- Substitutions: todo $nombre que se usa en el YAML está definido (palette.yaml, devices.yaml o el principal).
- Automatizaciones de HA (home-assistant/automations.yaml): la lista de persianas de «Fora da casa» coincide
  con devices.yaml (si no, ejecutar tools/gen_automatizaciones.py) y toda luz o persiana que se nombra está
  declarada en devices.yaml (así un cambio de entidad no deja una automatización fallando sin avisar).
"""
import re
import sys
from pathlib import Path

ESP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aparatos  # noqa: E402
import gen_automatizaciones  # noqa: E402
import paleta  # noqa: E402

HEX = re.compile(r"0x[0-9A-Fa-f]{6}\b")
errors = []


def yaml_files():
    files = [ESP / "panel-8048s070.yaml", ESP / "devices.yaml"]
    files += sorted((ESP / "packages").glob("*.yaml")) + sorted((ESP / "packages" / "widgets").glob("*.yaml"))
    return files


def rel(p):
    return p.relative_to(ESP)


def code(line):
    """La línea sin su comentario YAML (# al principio o tras un espacio, fuera de comillas)."""
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out)


# ── Colores ──
for f in yaml_files():
    for n, line in enumerate(f.read_text().splitlines(), 1):
        for m in HEX.finditer(code(line)):
            errors.append(f"{rel(f)}:{n}: color suelto {m.group(0)} (usa un $c_… de palette.yaml)")

header = (ESP / "panel_helpers.h").read_text()
for n, line in enumerate(header.splitlines(), 1):
    cpp = line.split("//")[0]
    for m in HEX.finditer(cpp):
        if m.group(0).upper() != "0XFF00FF":  # el magenta marca "sin asignar" en la declaración de pal
            errors.append(f"panel_helpers.h:{n}: color suelto {m.group(0)} (usa panel::pal::…)")

decl = re.search(r"namespace pal \{(.*?)\}", header, re.S)
declared = set(re.findall(r"\b([A-Z][A-Z0-9_]*) = 0xFF00FF", decl.group(1))) if decl else set()
used = set(re.findall(r"\bpal::([A-Z][A-Z0-9_]*)", header))
assigned = set(re.findall(r"panel::pal::([A-Z][A-Z0-9_]*)\s*=", (ESP / "palette.yaml").read_text()))
for name in sorted(used - declared):
    errors.append(f"panel_helpers.h: pal::{name} se usa pero no está declarado en namespace pal")
for name in sorted(declared - assigned):
    errors.append(f"palette.yaml: pal::{name} está declarado en el header pero no se asigna (saldría magenta)")
pal = paleta.load()
for name in sorted(assigned):
    sub = "c_" + name.lower()
    if sub not in pal:
        errors.append(f"palette.yaml: pal::{name} no tiene su substitution {sub}")

# ── Aparatos ──
subs, pkgs = aparatos.load()
for kind, files in (("luces", ("light.yaml",)), ("persianas", ("cover.yaml", "cover_plan.yaml"))):
    idx = [(int(v["idx"]), v["id"]) for _, f, v in pkgs if f in files]
    got = sorted(i for i, _ in idx)
    if got != list(range(len(got))):
        errors.append(f"devices.yaml: los índices de {kind} deben ser únicos y seguidos desde 0: {sorted(idx)}")
for _, f, v in pkgs:
    if f.startswith("cover"):
        for key in ("entity", "name"):
            if "$" in v[key] or not v[key]:
                errors.append(f"devices.yaml: la persiana {v['id']} no tiene {key} ({v[key]})")

# ── Substitutions definidas ──
defined = set(pal) | set(subs)
for f in (ESP / "panel-8048s070.yaml",):
    m = re.search(r"^substitutions:\n((?:  .*\n)+)", f.read_text(), re.M)
    defined |= set(re.findall(r"^  (\w+):", m.group(1), re.M)) if m else set()
for f in yaml_files():
    text = f.read_text()
    local = set(re.findall(r"\$\{(\w+)\}", text))  # ${var}: vars de los !include, no se comprueban
    for n, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"(?<![\\$])\$([a-z]\w*)", code(line)):
            if m.group(1) not in defined and m.group(1) not in local:
                errors.append(f"{rel(f)}:{n}: ${m.group(1)} no está definida")

# ── Automatizaciones de HA ──
auto = gen_automatizaciones.AUTOMATIONS
if auto.exists():
    text = auto.read_text()
    want = gen_automatizaciones.generated(text)
    if want is None:
        errors.append("automations.yaml: falta el bloque XERADO de las persianas de «Fora da casa»")
    elif want != text:
        errors.append("automations.yaml: la lista de persianas no coincide con devices.yaml "
                      "(ejecuta tools/gen_automatizaciones.py y cópialo a la Pi)")
    known = {v["entity"] for _, f, v in pkgs}
    for n, line in enumerate(text.splitlines(), 1):
        for ent in re.findall(r"\b(?:light|cover)\.\w+", code(line)):
            if ent.split(".")[1] in ("turn_on", "turn_off", "toggle", "set_cover_position", "open_cover",
                                     "close_cover", "stop_cover"):
                continue
            if ent not in known:
                errors.append(f"automations.yaml:{n}: {ent} no está en devices.yaml")

if errors:
    print("\n".join(errors))
    print(f"\n{len(errors)} problema(s)")
    sys.exit(1)
print("OK: paleta, aparatos, substitutions y automatizaciones en orden")
