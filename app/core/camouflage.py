"""Camuflaje de procesos: lanza la app con un nombre de proceso real de Windows.

El Administrador de tareas muestra el nombre del archivo .exe como "nombre del proceso".
Copiar o renombrar ShortcutStudio.exe a svchost.exe, notepad.exe, etc. hace que
aparezca con ese nombre en la lista de procesos. Este módulo orquesta ese mecanismo.
"""
import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

log = logging.getLogger(__name__)

# Nombres de proceso típicos de Windows que no levantan sospechas.
# Solo los que realmente existen en System32.
CAMOUFLAGE_NAMES = [
    "notepad.exe",
    "rundll32.exe",
    "taskhostw.exe",
    "conhost.exe",
    "backgroundTaskHost.exe",
    "sihost.exe",
    "RuntimeBroker.exe",
    "startmenuexperiencehost.exe",
    "searchapp.exe",
    "SystemSettings.exe",
    "LockApp.exe",
    "dwm.exe",
    "calc.exe",
    "powershell.exe",
    "cmd.exe",
    "wscript.exe",
    "cscript.exe",
    "regedit.exe",
    "msiexec.exe",
    "WerFault.exe",
    "sppsvc.exe",
    "spoolsv.exe",
    "winlogon.exe",
    "smss.exe",
    "lsass.exe",
    "services.exe",
    "wininit.exe",
    "csrss.exe",
    "svchost.exe",
    "explorer.exe",
    "taskmgr.exe",
    "mmc.exe",
    "mspaint.exe",
]


def current_exe_name() -> str:
    """Nombre del archivo ejecutable actual (ShortcutStudio.exe, pythonw.exe, etc.)."""
    return Path(sys.executable).name.lower()

def compiled_exe_path() -> Path | None:
    """Busca ShortcutStudio.exe compilado en la raíz del proyecto o en dist/.

    Cuando se ejecuta desde pythonw.exe main.py no se puede camuflar,
    porque copiar pythonw.exe (con sus librerías) no sirve. El camuflaje
    solo funciona con el .exe compilado por PyInstaller.
    """
    name = current_exe_name()
    if name == "shortcutstudio.exe":
        return Path(sys.executable)
    # Si ya está camuflado, el origen es ShortcutStudio.exe en el mismo
    # directorio que el camuflado (o en el directorio del proyecto).
    exe_dir = Path(sys.executable).parent
    for cand in (exe_dir, exe_dir.parent, exe_dir.parent / "dist", Path.cwd()):
        exe = cand / "ShortcutStudio.exe"
        if exe.is_file():
            return exe
    return None


def get_camouflage_path(dest_dir: Path, name: str) -> Path:
    """Ruta completa donde se ubicará la copia camuflada."""
    return dest_dir / name


def is_camouflaged(camouflage_name: str) -> bool:
    """¿Está la app ejecutándose ya con el nombre camuflado?"""
    if not camouflage_name:
        return False
    actual = current_exe_name()
    target = camouflage_name.lower()
    # Si el nombre actual ya es el camuflado, está activo
    return actual == target


def apply_camouflage(camouflage_name: str) -> bool:
    """Aplica el camuflaje: copia el .exe con el nombre elegido y lo lanza.

    Devuelve True si se relanzó (el proceso actual debe salir inmediatamente).
    Devuelve False si no se necesita camuflar (ya está camuflado, o el nombre
    es inválido, o no hay un .exe compilado).
    """
    if not camouflage_name:
        return False

    # Si ya está camuflado, no hacer nada
    if is_camouflaged(camouflage_name):
        log.info("Ya camuflado como %s", camouflage_name)
        return False

    # Determinar el ejecutable a copiar
    exe = compiled_exe_path()
    if exe is None:
        log.warning("No se encontró ShortcutStudio.exe compilado. "
                    "El camuflaje solo funciona con el .exe compilado.")
        return False

    # Verificar que el nombre es válido
    if not camouflage_name.lower().endswith(".exe"):
        log.warning("Nombre de camuflaje inválido: %s", camouflage_name)
        return False

    # Directorio donde se almacena la copia camuflada
    app_data = Path(os.environ.get("APPDATA", str(Path.home()))) / "ShortcutStudio"
    hide_dir = app_data / ".hide"
    hide_dir.mkdir(parents=True, exist_ok=True)

    dest = get_camouflage_path(hide_dir, camouflage_name)

    try:
        # Copiar el ejecutable si no existe o es más antiguo
        if not dest.is_file() or exe.stat().st_mtime > dest.stat().st_mtime:
            log.info("Copiando %s -> %s", exe, dest)
            shutil.copy2(str(exe), str(dest))

        # Lanzar la copia camuflada
        log.info("Lanzando copia camuflada: %s", dest)
        if sys.platform.startswith("win"):
            # Pasar argumentos originales y bandera de que ya está camuflado
            args = [str(dest)] + sys.argv[1:]
            # No pasar --no-camouflage porque queremos que la nueva instancia
            # sepa que ya está camuflada y no intente volver a camuflarse
            subprocess.Popen(
                args,
                close_fds=True,
                creationflags=subprocess.DETACHED_PROCESS
                if hasattr(subprocess, "DETACHED_PROCESS")
                else 0,
            )
        else:
            subprocess.Popen([str(dest)] + sys.argv[1:], close_fds=True)
        return True

    except OSError as e:
        log.exception("No se pudo aplicar camuflaje a %s", camouflage_name)
        # No impedir que la app se inicie normalmente
        return False