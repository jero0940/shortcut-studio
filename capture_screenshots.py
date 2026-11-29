"""Genera capturas de todas las páginas de ShortcutStudio."""
import sys, os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import pythoncom
pythoncom.CoInitialize()

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from app.core import config
from app.core.settings_store import SettingsStore
from app.core.storage import ProfileStorage
from app.core import icon_manager
from app.ui.theme import DARK_THEME
from app.ui.widgets.icons import settings_icon
from app.ui.main_window import MainWindow

assets = Path(__file__).resolve().parent / "assets"
assets.mkdir(exist_ok=True)

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setStyleSheet(DARK_THEME)

config.ensure_dirs()
icon_manager.ensure_builtin_icons(config.ICONS_DIR)

settings = SettingsStore(config.SETTINGS_FILE)
settings.load()
storage = ProfileStorage(config.PROFILES_FILE)
storage.load()

window = MainWindow(storage, settings)
window.show()
app.processEvents()

app_icon = settings_icon(settings, "app", 64)
if not app_icon.isNull():
    app.setWindowIcon(app_icon)

pages = [
    ("create",   0,  "Página de creación con buscador de apps"),
    ("profiles", 1,  "Lista de perfiles guardados"),
    ("settings", 2,  "Ajustes con camuflaje de procesos"),
]

def snap_all():
    for name, idx, desc in pages:
        if idx == 1:
            window.profiles_page.refresh()
        window._navigate(idx)
        app.processEvents()
        windows = app.topLevelWindows()
        if windows:
            windows[0].requestActivate()
        from PySide6.QtCore import QCoreApplication
        QCoreApplication.processEvents()
        pm = window.grab()
        path = str(assets / f"screenshot_{name}.png")
        pm.save(path)
        print(f"{name}: {path} ({pm.size().width()}x{pm.size().height()})")
    app.quit()

QTimer.singleShot(1500, snap_all)
sys.exit(app.exec())