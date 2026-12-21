"""Lee esphome/palette.yaml (la paleta del panel) para las herramientas en Python."""
import re
from pathlib import Path

PALETTE = Path(__file__).resolve().parents[1] / "palette.yaml"


def load() -> dict[str, int]:
    """{'c_bg': 0x0E1116, ...} en el orden del fichero."""
    out = {}
    for line in PALETTE.read_text().splitlines():
        m = re.match(r'\s+(c_\w+):\s*"0x([0-9A-Fa-f]{6})"', line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def by_value() -> dict[int, str]:
    """{0x0E1116: 'c_bg', ...}; si dos nombres comparten valor, gana el primero."""
    rev = {}
    for name, val in load().items():
        rev.setdefault(val, name)
    return rev


HEX = re.compile(r"0x([0-9A-Fa-f]{6})\b")


def name_colors(text: str) -> str:
    """Cambia cada 0xRRGGBB de la paleta por su $nombre (las que no estén se quedan y avisa comprobar_paleta)."""
    rev = by_value()
    return HEX.sub(lambda m: "$" + rev[int(m.group(1), 16)] if int(m.group(1), 16) in rev else m.group(0), text)
