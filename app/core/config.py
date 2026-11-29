"""Rutas y constantes de la aplicación."""
import os
import ctypes
from pathlib import Path

APP_NAME = "ShortcutStudio"
VERSION = "1.1.0"

SYSTEM_ROOT = Path(os.environ.get("SystemRoot", r"C:\Windows"))
SHELL32_DLL = SYSTEM_ROOT / "System32" / "shell32.dll"

DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / APP_NAME
ICONS_DIR = DATA_DIR / "icons"
LOGS_DIR = DATA_DIR / "logs"
PROFILES_FILE = DATA_DIR / "profiles.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
LOG_FILE = LOGS_DIR / "app.log"


def ensure_dirs() -> None:
    for d in (DATA_DIR, ICONS_DIR, LOGS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def desktop_dir() -> Path:
    """Escritorio real del usuario (respeta redirección a OneDrive)."""
    buf = ctypes.create_unicode_buffer(260)
    # CSIDL_DESKTOPDIRECTORY = 0x10
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf) == 0 and buf.value:
        p = Path(buf.value)
        if p.is_dir():
            return p
    return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
