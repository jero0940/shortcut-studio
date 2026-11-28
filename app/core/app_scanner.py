"""Detección de aplicaciones instaladas (solo lectura, no ejecuta nada)."""
import logging
import os
import winreg
from pathlib import Path

from win32com.client import Dispatch

from app.core.models import AppInfo

log = logging.getLogger(__name__)

UNINSTALL_KEYS = [
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
]
_SKIP_WORDS = ("unins", "uninstall", "desinstal", "setup", "redist")


def _is_uninstaller(*texts: str) -> bool:
    return any(w in t.lower() for t in texts for w in _SKIP_WORDS)


def _start_menu_dirs() -> list[Path]:
    dirs = []
    for env in ("APPDATA", "PROGRAMDATA"):
        base = os.environ.get(env)
        if base:
            dirs.append(Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs")
    return [d for d in dirs if d.is_dir()]


def _scan_start_menu(seen: dict, progress=None) -> None:
    shell = Dispatch("WScript.Shell")
    for root in _start_menu_dirs():
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                if not f.lower().endswith(".lnk"):
                    continue
                try:
                    sc = shell.CreateShortCut(str(Path(dirpath) / f))
                    target = sc.TargetPath
                    if (target and target.lower().endswith(".exe")
                            and os.path.isfile(target)
                            and not _is_uninstaller(f, Path(target).name)):
                        key = os.path.normcase(target)
                        if key not in seen:
                            seen[key] = AppInfo(name=Path(f).stem, path=target,
                                                 source="Menú Inicio")
                except Exception:
                    log.debug("No se pudo leer el acceso %s", f, exc_info=True)
        if progress:
            progress()


def _read_uninstall_entry(hkey, subkey_name: str) -> AppInfo | None:
    try:
        with winreg.OpenKey(hkey, subkey_name) as sk:
            def _val(name, default=""):
                try:
                    return winreg.QueryValueEx(sk, name)[0]
                except FileNotFoundError:
                    return default

            display_name = _val("DisplayName")
            if not display_name:
                return None
            if _val("SystemComponent", 0) == 1:
                return None  # componente interno de Windows, no una app de usuario

            icon_path = _val("DisplayIcon")
            install_location = _val("InstallLocation")

            exe_path = ""
            if icon_path:
                candidate = icon_path.split(",")[0].strip('"')
                if candidate.lower().endswith(".exe") and os.path.isfile(candidate):
                    exe_path = candidate
            if not exe_path and install_location and os.path.isdir(install_location):
                try:
                    for fname in os.listdir(install_location):
                        if fname.lower().endswith(".exe") and not _is_uninstaller(fname):
                            exe_path = os.path.join(install_location, fname)
                            break
                except OSError:
                    pass
            if not exe_path or _is_uninstaller(display_name, exe_path):
                return None

            return AppInfo(name=str(display_name), path=exe_path,
                            source="Programas instalados")
    except OSError:
        return None


def _scan_registry(seen: dict, progress=None) -> None:
    for hkey, path in UNINSTALL_KEYS:
        try:
            with winreg.OpenKey(hkey, path) as key:
                count = winreg.QueryInfoKey(key)[0]
                for i in range(count):
                    try:
                        sub = winreg.EnumKey(key, i)
                    except OSError:
                        continue
                    info = _read_uninstall_entry(hkey, f"{path}\\{sub}")
                    if info:
                        k = os.path.normcase(info.path)
                        if k not in seen:
                            seen[k] = info
        except OSError:
            continue  # la clave no existe en este equipo (normal en 32 bits, por ejemplo)
        if progress:
            progress()


def scan_installed_apps(progress=None) -> list[AppInfo]:
    """Combina Menú Inicio + registro de desinstalación.

    Es de solo lectura: jamás abre, mueve ni modifica ningún ejecutable,
    solo recopila nombre + ruta para que el usuario elija de una lista.
    `progress`, si se pasa, se llama sin argumentos tras cada fase para
    poder actualizar una barra de progreso en la interfaz.
    """
    seen: dict[str, AppInfo] = {}
    _scan_start_menu(seen, progress)
    _scan_registry(seen, progress)
    return sorted(seen.values(), key=lambda a: a.name.casefold())
