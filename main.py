"""Shortcut Studio — punto de entrada."""
import sys
import logging

import pythoncom
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QFont

from app.core import config, icon_manager
from app.core.logging_config import setup_logging
from app.core.settings_store import SettingsStore
from app.core.storage import ProfileStorage
from app.ui.theme import DARK_THEME
from app.ui.main_window import MainWindow

log = logging.getLogger(__name__)


def _excepthook(exc_type, exc, tb):
    log.critical("Excepción no controlada", exc_info=(exc_type, exc, tb))
    QMessageBox.critical(None, "Error inesperado",
                          f"{exc_type.__name__}: {exc}\n\nDetalles en el registro (Ajustes).")


def main() -> int:
    config.ensure_dirs()
    setup_logging(config.LOGS_DIR)
    sys.excepthook = _excepthook

    # --- camuflaje (antes de crear la ventana) ---
    from app.core.camouflage import apply_camouflage, is_camouflaged
    try:
        settings_camo = SettingsStore(config.SETTINGS_FILE)
        settings_camo.load()
        camo_name = settings_camo.get("camouflage_name", "")
        if camo_name and not is_camouflaged(camo_name):
            log.info("Aplicando camuflaje como «%s»", camo_name)
            if apply_camouflage(camo_name):
                # La copia camuflada se lanzó. Salir de este proceso.
                log.info("Relanzado como %s — saliendo", camo_name)
                return 0
    except Exception:
        log.exception("Error al intentar camuflaje")

    # --- creación normal de la ventana ---
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setApplicationVersion(config.VERSION)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(DARK_THEME)

    pythoncom.CoInitialize()
    try:
        icon_manager.ensure_builtin_icons(config.ICONS_DIR)

        settings = SettingsStore(config.SETTINGS_FILE)
        settings.load()
        storage = ProfileStorage(config.PROFILES_FILE)
        storage.load()

        from app.ui.widgets.icons import settings_icon
        app_icon = settings_icon(settings, "app", 64)
        if not app_icon.isNull():
            app.setWindowIcon(app_icon)

        window = MainWindow(storage, settings)
        window.show()
        return app.exec()
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    sys.exit(main())