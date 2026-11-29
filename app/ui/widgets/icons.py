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
    """Crea una sola vez el .ico del icono real que Windows asigna a archivos .dll.

    Usa la API nativa SHGetFileInfoW — el mismo mecanismo que el Explorador —
    para obtener el HICON exacto (engranaje con documentos, shell32.dll índice 91),
    en vez del genérico que da QFileIconProvider.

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
        img = _get_dll_hicon_image()
        if img is None:
            return dest
        icon_manager.save_ico(img, dest)
        _dll_icon_path = dest
    except (OSError, ValueError):
        pass
    return dest


def _get_dll_hicon_image() -> Image.Image | None:
    """Extrae el HICON que Windows asigna a los archivos .dll vía SHGetFileInfoW."""
    import ctypes
    from ctypes import wintypes

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

    class SHFILEINFOW(ctypes.Structure):
        _fields_ = [
            ("hIcon", wintypes.HANDLE),
            ("iIcon", ctypes.c_int),
            ("dwAttributes", wintypes.DWORD),
            ("szDisplayName", wintypes.WCHAR * 260),
            ("szTypeName", wintypes.WCHAR * 80),
        ]

    SHGFI_ICON = 0x100
    SHGFI_USEFILEATTRIBUTES = 0x10
    FILE_ATTRIBUTE_NORMAL = 0x80
    DI_NORMAL = 0x0003
    DIB_RGB_COLORS = 0

    shell32.SHGetFileInfoW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.POINTER(SHFILEINFOW), ctypes.c_int, wintypes.UINT,
    ]
    shell32.SHGetFileInfoW.restype = wintypes.UINT

    sfi = SHFILEINFOW()
    r = shell32.SHGetFileInfoW(
        r".dll", FILE_ATTRIBUTE_NORMAL,
        ctypes.byref(sfi), ctypes.sizeof(SHFILEINFOW),
        SHGFI_ICON | SHGFI_USEFILEATTRIBUTES)
    if not r or not sfi.hIcon:
        return None

    SZ = 256
    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]
    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    screen = user32.GetDC(None)
    mem = gdi32.CreateCompatibleDC(screen)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = SZ
    bmi.bmiHeader.biHeight = -SZ
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    bits = ctypes.c_void_p()
    hbmp = gdi32.CreateDIBSection(mem, ctypes.byref(bmi), DIB_RGB_COLORS,
                                  ctypes.byref(bits), None, 0)
    img = None
    if hbmp and bits.value:
        old = gdi32.SelectObject(mem, hbmp)
        user32.DrawIconEx(mem, 0, 0, sfi.hIcon, SZ, SZ, 0, None, DI_NORMAL)
        raw = ctypes.string_at(bits.value, SZ * SZ * 4)
        img = Image.frombuffer("RGBA", (SZ, SZ), raw, "raw", "BGRA", 0, 1).copy()
        gdi32.SelectObject(mem, old)
        gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(None, screen)
    user32.DestroyIcon(sfi.hIcon)
    return img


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
