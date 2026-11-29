"""Extracción de iconos reales de Windows (.exe, .dll, .ico) por índice.

Usa la API nativa (`ExtractIconExW` + `DrawIconEx` sobre un DIB de 32 bits),
así que sirve para *cualquier* icono de *cualquier* ejecutable o biblioteca,
no solo para el icono principal del archivo. No importa Qt: devuelve
`PIL.Image`, y la interfaz lo convierte a `QIcon`/`QPixmap`.
"""
import ctypes
import logging
from ctypes import wintypes
from pathlib import Path

from PIL import Image

log = logging.getLogger(__name__)

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

DI_NORMAL = 0x0003
DIB_RGB_COLORS = 0
BI_RGB = 0


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


shell32.ExtractIconExW.argtypes = [
    wintypes.LPCWSTR, ctypes.c_int,
    ctypes.POINTER(wintypes.HICON), ctypes.POINTER(wintypes.HICON), wintypes.UINT,
]
shell32.ExtractIconExW.restype = wintypes.UINT

user32.DrawIconEx.argtypes = [
    wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HICON,
    ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.HBRUSH, wintypes.UINT,
]
user32.DrawIconEx.restype = wintypes.BOOL

user32.DestroyIcon.argtypes = [wintypes.HICON]
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateDIBSection.argtypes = [
    wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
    ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wintypes.HDC]
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]


def count_icons(path: str | Path) -> int:
    """Número de iconos que contiene un .exe, .dll o .ico (0 si no se puede leer)."""
    p = Path(path)
    if not p.is_file():
        return 0
    try:
        return int(shell32.ExtractIconExW(str(p), -1, None, None, 0))
    except OSError:
        log.debug("No se pudo contar iconos de %s", p, exc_info=True)
        return 0


def render_icon(path: str | Path, index: int = 0, size: int = 32) -> Image.Image | None:
    """Devuelve el icono `index` del archivo como imagen RGBA de `size` px."""
    p = Path(path)
    if not p.is_file():
        return None

    large = wintypes.HICON()
    small = wintypes.HICON()
    try:
        found = shell32.ExtractIconExW(str(p), int(index),
                                      ctypes.byref(large), ctypes.byref(small), 1)
    except OSError:
        log.debug("ExtractIconExW falló para %s,%s", p, index, exc_info=True)
        return None
    if not found:
        return None

    hicon = large.value or small.value
    if not hicon:
        return None

    screen = user32.GetDC(None)
    mem = gdi32.CreateCompatibleDC(screen)
    bits = ctypes.c_void_p()
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = size
    bmi.bmiHeader.biHeight = -size          # negativo: filas de arriba abajo
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = BI_RGB

    hbmp = gdi32.CreateDIBSection(mem, ctypes.byref(bmi), DIB_RGB_COLORS,
                                  ctypes.byref(bits), None, 0)
    old = None
    try:
        if not hbmp or not bits.value:
            return None
        old = gdi32.SelectObject(mem, hbmp)
        user32.DrawIconEx(mem, 0, 0, hicon, size, size, 0, None, DI_NORMAL)
        raw = ctypes.string_at(bits.value, size * size * 4)
        img = Image.frombuffer("RGBA", (size, size), raw, "raw", "BGRA", 0, 1).copy()
        # Iconos antiguos sin canal alfa: Windows deja alfa 0 en todo el bitmap.
        if img.getchannel("A").getextrema()[1] == 0:
            img.putalpha(255)
        return img
    finally:
        if old:
            gdi32.SelectObject(mem, old)
        if hbmp:
            gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, screen)
        user32.DestroyIcon(hicon)


def save_icon_as_ico(path: str | Path, index: int, dest: str | Path) -> Path:
    """Extrae un icono y lo guarda como .ico multi-tamaño (16…256 px)."""
    img = render_icon(path, index, 256)
    if img is None:
        raise ValueError(f"El archivo no contiene el icono {index}: {path}")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format="ICO",
             sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                    (64, 64), (128, 128), (256, 256)])
    return dest
