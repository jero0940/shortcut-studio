"""Gestión de iconos: biblioteca integrada (blanco y negro) y conversión imagen → .ico."""
import logging
import math
from pathlib import Path

from PIL import Image, ImageDraw

log = logging.getLogger(__name__)
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48),
             (64, 64), (128, 128), (256, 256)]

BLACK = (17, 17, 17, 255)
GRAY = (120, 120, 120, 255)
WHITE = (255, 255, 255, 255)


def _canvas():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    return img, d


def _icon_gear():
    img, d = _canvas()
    d.ellipse([64, 64, 192, 192], outline=BLACK, width=20)
    for a in range(0, 360, 45):
        x = 128 + 96 * math.cos(math.radians(a))
        y = 128 + 96 * math.sin(math.radians(a))
        d.ellipse([x - 18, y - 18, x + 18, y + 18], fill=BLACK)
    d.ellipse([106, 106, 150, 150], outline=BLACK, width=16)
    return img


def _icon_update():
    img, d = _canvas()
    d.arc([52, 52, 204, 204], start=205, end=345, fill=BLACK, width=18)
    d.polygon([(196, 70), (222, 116), (170, 114)], fill=BLACK)
    d.arc([52, 52, 204, 204], start=25, end=165, fill=BLACK, width=18)
    d.polygon([(60, 186), (34, 140), (86, 142)], fill=BLACK)
    return img


def _icon_terminal():
    img, d = _canvas()
    d.rounded_rectangle([36, 56, 220, 200], radius=18, outline=BLACK, width=14)
    d.line([(72, 100), (108, 128), (72, 156)], fill=BLACK, width=14, joint="curve")
    d.line([(130, 158), (182, 158)], fill=BLACK, width=14)
    return img


def _icon_document():
    img, d = _canvas()
    d.polygon([(68, 36), (156, 36), (196, 76), (196, 220), (68, 220)],
              outline=BLACK, width=12)
    d.line([(156, 36), (156, 76), (196, 76)], fill=BLACK, width=12)
    for y in (116, 146, 176):
        d.line([(92, y), (172, y)], fill=BLACK, width=12)
    return img


def _icon_shield():
    img, d = _canvas()
    d.polygon([(128, 34), (204, 68), (194, 152), (128, 222),
               (62, 152), (52, 68)], outline=BLACK, width=14)
    d.line([(92, 124), (120, 154), (170, 98)], fill=BLACK, width=16, joint="curve")
    return img


def _icon_folder():
    img, d = _canvas()
    d.polygon([(40, 84), (104, 84), (122, 106), (216, 106),
               (216, 196), (40, 196)], outline=BLACK, width=14)
    d.line([(40, 106), (216, 106)], fill=BLACK, width=14)
    return img


BUILDERS = {
    "servicio": _icon_gear,
    "actualizador": _icon_update,
    "herramienta": _icon_terminal,
    "documento": _icon_document,
    "escudo": _icon_shield,
    "carpeta": _icon_folder,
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


def save_ico(img: Image.Image, dest: str | Path) -> Path:
    """Guarda una imagen PIL como .ico multi-tamaño, centrada y cuadrada."""
    img = img.convert("RGBA")
    w, h = img.size
    side = max(w, h)
    if w != h:
        square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        square.paste(img, ((side - w) // 2, (side - h) // 2))
        img = square
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format="ICO", sizes=ICO_SIZES)
    return dest


def convert_image_to_ico(src: str | Path, dest: str | Path) -> Path:
    img = Image.open(src).convert("RGBA")
    save_ico(img, dest)
    log.info("Imagen convertida a icono: %s -> %s", src, dest)
    return Path(dest)


def list_library(icon_dir: Path) -> list[Path]:
    return sorted(icon_dir.glob("*.ico"), key=lambda p: p.name.casefold())


def icon_for_target(target: str | Path) -> tuple[str, int]:
    """Icono por defecto de un programa: el primero incrustado en su .exe."""
    p = Path(target)
    return (str(p), 0) if p.is_file() else ("", 0)
