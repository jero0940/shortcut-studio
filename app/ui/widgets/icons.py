"""Iconos para la interfaz: del sistema, de un .exe/.dll/.ico por índice, o de un perfil."""
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QFileInfo, QSize
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import QFileIconProvider

from app.core import config, icon_manager, win_icons

_provider: QFileIconProvider | None = None
_file_cache: dict[str, QIcon] = {}
_index_cache: dict[tuple[str, int, int], QIcon] = {}
_dll_icon_path: Path | None = None


def _icon_provider() -> QFileIconProvider:
    global _provider
    if _provider is None:
        _provider = QFileIconProvider()
    return _provider


def pixmap_from_pil(img) -> QPixmap:
    img = img.convert("RGBA")
    data = img.tobytes("raw", "RGBA")
    qimg = QImage(data, img.width, img.height, QImage.Format.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())


def file_icon(path: str, size: int = 32) -> QIcon:
    """Icono que Windows asocia a un archivo (para .exe y .lnk resuelve el destino)."""
    if not path:
        return QIcon()
    key = str(path).casefold()
    if key in _file_cache:
        return _file_cache[key]
    icon = _icon_provider().icon(QFileInfo(str(path)))
    _file_cache[key] = icon
    return icon


def _render(path: str, index: int, size: int) -> QIcon:
    img = win_icons.render_icon(path, index, size)
    if img is None:
        return QIcon()
    return QIcon(pixmap_from_pil(img))


def icon_at(path: str, index: int = 0, size: int = 32) -> QIcon:
    """Icono `index` del archivo. Para .ico/.exe usa Qt; para .dll renderiza el índice."""
    if not path:
        return QIcon()
    key = (str(path).casefold(), int(index), int(size))
    if key in _index_cache:
        return _index_cache[key]

    lower = str(path).casefold()
    icon = QIcon()
    if lower.endswith(".ico"):
        icon = QIcon(str(path))
    elif index == 0 and lower.endswith((".exe", ".lnk")):
        icon = file_icon(path, size)
        if icon.isNull() or size >= 48:
            icon = _render(path, index, size)
    else:
        icon = _render(path, index, size)

    _index_cache[key] = icon
    return icon


def ensure_dll_icon(icon_dir: Path | None = None) -> Path:
    """Crea una sola vez el .ico del icono genérico de un archivo .dll de Windows.

    Se usa como icono por defecto de la aplicación y de los accesos nuevos.
    """
    global _dll_icon_path
    if _dll_icon_path is not None and _dll_icon_path.is_file():
        return _dll_icon_path

    dest = Path(icon_dir or config.ICONS_DIR) / "sistema-dll.ico"
    if dest.is_file():
        _dll_icon_path = dest
        return dest

    try:
        icon = _icon_provider().icon(QFileInfo(str(config.SHELL32_DLL)))
        pm = icon.pixmap(QSize(256, 256))
        if pm.isNull():
            return dest
        qimg = pm.toImage().convertToFormat(QImage.Format.Format_RGBA8888)
        img = Image.frombytes(
            "RGBA", (qimg.width(), qimg.height()), bytes(qimg.constBits()))
        icon_manager.save_ico(img, dest)
        _dll_icon_path = dest
    except (OSError, ValueError):
        return dest
    return dest


def settings_icon_location(settings, prefix: str) -> tuple[str, int]:
    """Ruta e índice del icono guardado en ajustes; si no vale, el icono .dll."""
    path = str(settings.get(f"{prefix}_icon_path") or "")
    index = int(settings.get(f"{prefix}_icon_index") or 0)
    if path and Path(path).is_file() and not icon_at(path, index, 32).isNull():
        return path, index
    dll = ensure_dll_icon()
    return (str(dll), 0) if dll.is_file() else ("", 0)


def settings_icon(settings, prefix: str, size: int = 64) -> QIcon:
    path, index = settings_icon_location(settings, prefix)
    return icon_at(path, index, size) if path else QIcon()


def profile_icon(icon_path: str, icon_index: int, target: str, size: int = 32) -> QIcon:
    """Icono efectivo de un perfil: el elegido o, si no hay, el del programa."""
    if icon_path:
        icon = icon_at(icon_path, icon_index, size)
        if not icon.isNull():
            return icon
    return icon_at(target, 0, size)


def clear_cache() -> None:
    _file_cache.clear()
    _index_cache.clear()
