"""Creación REAL de accesos .lnk mediante COM (WScript.Shell).

No modifica el ejecutable original, no inyecta nada en ningún proceso:
solo escribe un archivo .lnk que apunta al programa elegido por el usuario,
con el nombre, icono, descripción y argumentos que éste configure.
"""
import logging
from pathlib import Path

from win32com.client import Dispatch

from app.core.models import ShortcutProfile
from app.core.validation import ValidationError

log = logging.getLogger(__name__)


def _shell():
    return Dispatch("WScript.Shell")


def read_shortcut(lnk_path: str | Path) -> dict:
    sc = _shell().CreateShortCut(str(lnk_path))
    return {"target": sc.TargetPath, "arguments": sc.Arguments,
            "working_dir": sc.WorkingDirectory, "description": sc.Description,
            "icon": sc.IconLocation, "window_style": sc.WindowStyle}


def effective_target(path: str | Path) -> str:
    """Si 'path' es un .lnk, resuelve a qué .exe apunta realmente."""
    p = Path(path)
    if p.suffix.lower() == ".lnk":
        target = read_shortcut(p)["target"]
        if target and Path(target).is_file():
            return target
        raise ValidationError("El acceso seleccionado no apunta a un ejecutable válido.")
    return str(p)


def unique_lnk_path(directory: str | Path, name: str) -> Path:
    base = Path(directory) / f"{name}.lnk"
    if not base.exists():
        return base
    for i in range(2, 1000):
        cand = Path(directory) / f"{name} ({i}).lnk"
        if not cand.exists():
            return cand
    raise ValidationError("No se pudo generar un nombre de archivo único.")


def create_shortcut(p: ShortcutProfile, lnk_path: str | Path) -> str:
    target = effective_target(p.target)
    sc = _shell().CreateShortCut(str(lnk_path))
    sc.TargetPath = target
    sc.Arguments = p.arguments
    sc.WorkingDirectory = p.working_dir or str(Path(target).parent)
    sc.Description = p.description[:250]
    sc.IconLocation = f"{p.icon_path or target},{p.icon_index}"
    sc.WindowStyle = p.window_style if p.window_style in (1, 3, 7) else 1
    sc.Save()
    log.info("Acceso creado: %s -> %s", lnk_path, target)
    return str(lnk_path)


def delete_shortcut(lnk_path: str | Path) -> None:
    p = Path(lnk_path)
    if p.is_file():
        p.unlink()
        log.info("Acceso eliminado: %s", p)
