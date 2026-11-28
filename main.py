"""Shortcut Studio — punto de entrada."""
import sys
import logging

import pythoncom
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QIcon, QFont

from app.core import config, icon_manager
from app.core.logging_config import setup_logging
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

    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setApplicationVersion(config.VERSION)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(DARK_THEME)

    pythoncom.CoInitialize()
    try:
        icons = icon_manager.ensure_builtin_icons(config.ICONS_DIR)
        if icons:
            app.setWindowIcon(QIcon(str(icons[0])))

        storage = ProfileStorage(config.PROFILES_FILE)
        storage.load()

        window = MainWindow(storage)
        window.show()
        return app.exec()
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    sys.exit(main())
