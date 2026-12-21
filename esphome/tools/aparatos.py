"""Lee esphome/devices.yaml (luces y persianas del panel) para las herramientas en Python.

    import aparatos
    L = aparatos.lights()   # L.pasillo_hab → 1 (índice en panel::LIGHTS)
    C = aparatos.covers()   # C.dorm → 4 (índice en panel::COVERS)
    aparatos.light_entities()  # {1: "light.luz_pasillo_habitacion", ...}
"""
import re
from pathlib import Path
from types import SimpleNamespace

import yaml

DEVICES = Path(__file__).resolve().parents[1] / "devices.yaml"


class _Loader(yaml.SafeLoader):
    pass


# `!include {file: ..., vars: {...}}` → el propio diccionario (aquí solo interesan las vars)
_Loader.add_constructor("!include", lambda loader, node: (
    loader.construct_mapping(node, deep=True) if isinstance(node, yaml.MappingNode) else loader.construct_scalar(node)))


def _resolve(value, subs):
    """Aplica las substitutions de ESPHome ($nombre y ${nombre}), también anidadas."""
    if not isinstance(value, str):
        return value
    for _ in range(5):
        new = re.sub(r"\$\{?(\w+)\}?", lambda m: str(subs.get(m.group(1), m.group(0))), value)
        if new == value:
            break
        value = new
    return value


def load():
    """(substitutions, [(paquete, vars resueltas), ...]) de devices.yaml."""
    data = yaml.load(DEVICES.read_text(), Loader=_Loader)
    subs = {k: str(v) for k, v in data["substitutions"].items()}
    pkgs = []
    for name, inc in data["packages"].items():
        v = {k: _resolve(str(x), subs) for k, x in inc["vars"].items()}
        pkgs.append((name, Path(inc["file"]).name, v))
    return subs, pkgs


def lights() -> SimpleNamespace:
    return SimpleNamespace(**{v["id"]: int(v["idx"]) for _, f, v in load()[1] if f == "light.yaml"})


def covers() -> SimpleNamespace:
    return SimpleNamespace(**{v["id"]: int(v["idx"]) for _, f, v in load()[1] if f.startswith("cover")})


def light_entities() -> dict[int, str]:
    return {int(v["idx"]): v["entity"] for _, f, v in load()[1] if f == "light.yaml"}
