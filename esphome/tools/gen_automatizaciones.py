#!/usr/bin/env python3
"""Escribe en home-assistant/automations.yaml la lista de persianas de «Fora da casa» desde devices.yaml.

HA no puede leer devices.yaml, así que la lista (entidad y orientación de cada persiana) se copia aquí entre
las marcas `# >>> XERADO` y `# <<< XERADO`. Después hay que copiar automations.yaml a la Pi y recargar las
automatizaciones. tools/comprobar.py avisa si el bloque no coincide con devices.yaml.

Uso:  python3 tools/gen_automatizaciones.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aparatos  # noqa: E402

AUTOMATIONS = Path(__file__).resolve().parents[2] / "home-assistant" / "automations.yaml"
START = "# >>> XERADO por esphome/tools/gen_automatizaciones.py desde devices.yaml: non editar a man"
END = "# <<< XERADO"
BLOCK = re.compile(r"^( *)# >>> XERADO por esphome/tools/gen_automatizaciones\.py[^\n]*\n.*?^ *# <<< XERADO\n",
                   re.S | re.M)


def block(indent):
    pad = " " * indent
    covers = sorted((int(v["idx"]), v) for _, f, v in aparatos.load()[1] if f.startswith("cover"))
    lines = [pad + START]
    lines += [f"{pad}- {{entity: {v['entity']}, facing: {int(v['facing'])}}}" for _, v in covers]
    lines.append(pad + END)
    return "\n".join(lines) + "\n"


def generated(text):
    """El texto con el bloque XERADO como debería estar (None si no hay bloque)."""
    m = BLOCK.search(text)
    if not m:
        return None
    return text[:m.start()] + block(len(m.group(1))) + text[m.end():]


if __name__ == "__main__":
    text = AUTOMATIONS.read_text()
    new = generated(text)
    if new is None:
        sys.exit(f"✗ {AUTOMATIONS}: no encuentro las marcas del bloque XERADO")
    if new != text:
        AUTOMATIONS.write_text(new)
        print("automations.yaml: lista de persianas actualizada (cópiala a la Pi y recarga las automatizaciones)")
    else:
        print("automations.yaml: ya estaba al día")
