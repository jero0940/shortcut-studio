"""Gestión de iconos: biblioteca integrada y conversión imagen → .ico."""
import logging
import math
from pathlib import Path

from PIL import Image, ImageDraw

log = logging.getLogger(__name__)
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48),
             (64, 64), (128, 128), (256, 256)]

BG = (43, 50, 68, 255)
BLUE = (110, 168, 254, 255)
GREEN = (87, 199, 163, 255)
AMBER = (224, 175, 104, 255)
LIGHT = (230, 233, 239, 255)
DARK = (28, 31, 39, 255)


def _canvas():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, 248, 248], radius=52, fill=BG)
    return img, d


def _icon_gear():
    img, d = _canvas()
    d.ellipse([70, 70, 186, 186], outline=BLUE, width=26)
    for a in range(0, 360, 45):
        x = 128 + 92 * math.cos(math.radians(a))
        y = 128 + 92 * math.sin(math.radians(a))
        d.ellipse([x - 19, y - 19, x + 19, y + 19], fill=BLUE)
    d.ellipse([112, 112, 144, 144], fill=BLUE)
    return img


def _icon_update():
    img, d = _canvas()
    d.arc([56, 56, 200, 200], start=210, end=340, fill=GREEN, width=22)
    d.polygon([(196, 78), (216, 118), (172, 116)], fill=GREEN)
    d.arc([56, 56, 200, 200], start=30, end=160, fill=GREEN, width=22)
    d.polygon([(60, 178), (40, 138), (84, 140)], fill=GREEN)
    return img


def _icon_terminal():
    img, d = _canvas()
    d.rounded_rectangle([44, 60, 212, 196], radius=18, outline=AMBER, width=14)
    d.line([(76, 102), (108, 128), (76, 154)], fill=AMBER, width=14, joint="curve")
    d.line([(126, 158), (172, 158)], fill=AMBER, width=14)
    return img


def _icon_document():
    img, d = _canvas()
    d.polygon([(76, 44), (158, 44), (192, 80), (192, 212), (76, 212)], fill=LIGHT)
    d.polygon([(158, 44), (158, 80), (192, 80)], fill=(170, 178, 195, 255))
    for y in (112, 140, 168):
        d.line([(96, y), (172, y)], fill=DARK, width=10)
    return img


def _icon_shield():
    img, d = _canvas()
    d.polygon([(128, 38), (202, 70), (192, 152), (128, 218),
               (64, 152), (54, 70)], fill=GREEN)
    d.line([(94, 124), (120, 152), (166, 100)], fill=DARK, width=16, joint="curve")
    return img


BUILDERS = {
    "servicio": _icon_gear,
    "actualizador": _icon_update,
    "herramienta": _icon_terminal,
    "documento": _icon_document,
    "escudo": _icon_shield,
}


def ensure_builtin_icons(icon_dir: Path) -> list[Path]:
    icon_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, builder in BUILDERS.items():
        path = icon_dir / f"{name}.ico"
        if not path.exists():
            try:
                builder().save(path, format="ICO", sizes=ICO_SIZES)
            except OSError:
                log.exception("No se pudo generar el icono %s", path)
                continue
        paths.append(path)
    return paths


def convert_image_to_ico(src: str | Path, dest: str | Path) -> Path:
    img = Image.open(src).convert("RGBA")
    w, h = img.size
    side = max(w, h)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(img, ((side - w) // 2, (side - h) // 2))
    square.save(dest, format="ICO", sizes=ICO_SIZES)
    log.info("Imagen convertida a icono: %s -> %s", src, dest)
    return Path(dest)


def list_library(icon_dir: Path) -> list[Path]:
    return sorted(icon_dir.glob("*.ico"), key=lambda p: p.name.casefold())
