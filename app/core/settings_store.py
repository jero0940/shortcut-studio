"""Preferencias de la interfaz: geometría de ventana, última carpeta, página.

Se guardan en un JSON aparte de los perfiles para no mezclar datos del usuario
(accesos creados) con estado de la ventana. Escritura atómica, igual que
`storage.py`.
"""
import json
import logging
import os
from pathlib import Path

log = logging.getLogger(__name__)

DEFAULTS = {
    "window_geometry": "",   # bytes de QWidget.saveGeometry() en base64
    "window_state": "",      # bytes de QMainWindow.saveState() en base64
    "last_output_dir": "",
    "last_page": 0,
    # Icono de la ventana de Shortcut Studio (vacío = icono de archivo .dll).
    "app_icon_path": "",
    "app_icon_index": 0,
    # Icono que usan los accesos nuevos si no se elige otro.
    "shortcut_icon_path": "",
    "shortcut_icon_index": 0,
    # Camuflaje de proceso en el Administrador de tareas.
    "camouflage_name": "",
}


class SettingsStore:
    def __init__(self, file: Path):
        self.file = Path(file)
        self._data: dict = dict(DEFAULTS)

    def load(self) -> None:
        self._data = dict(DEFAULTS)
        if not self.file.exists():
            return
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for key in DEFAULTS:
                    if key in data and isinstance(data[key], type(DEFAULTS[key])):
                        self._data[key] = data[key]
        except (json.JSONDecodeError, OSError) as e:
            log.warning("No se pudieron leer los ajustes %s: %s", self.file, e)

    def get(self, key: str, default=None):
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value) -> None:
        if self._data.get(key) == value:
            return
        self._data[key] = value
        self._save()

    def _save(self) -> None:
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            os.replace(tmp, self.file)
        except OSError as e:
            log.warning("No se pudieron guardar los ajustes: %s", e)
