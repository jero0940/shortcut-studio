"""Página: ajustes, rutas de datos y acceso al registro de errores."""
import os
import subprocess
import sys

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFormLayout, QGroupBox

from app.core import config


class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Ajustes")
        title.setObjectName("PageTitle")
        subtitle = QLabel(f"{config.APP_NAME} — versión {config.VERSION}")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        box = QGroupBox("Datos de la aplicación")
        form = QFormLayout(box)
        form.addRow("Carpeta de datos:", QLabel(str(config.DATA_DIR)))
        form.addRow("Perfiles guardados:", QLabel(str(config.PROFILES_FILE)))
        form.addRow("Biblioteca de iconos:", QLabel(str(config.ICONS_DIR)))
        form.addRow("Registro de errores:", QLabel(str(config.LOG_FILE)))

        open_data_btn = QPushButton("Abrir carpeta de datos")
        open_data_btn.clicked.connect(lambda: self._open_folder(config.DATA_DIR))
        open_logs_btn = QPushButton("Abrir carpeta de registros")
        open_logs_btn.clicked.connect(lambda: self._open_folder(config.LOGS_DIR))
        form.addRow(open_data_btn)
        form.addRow(open_logs_btn)

        root.addWidget(box)
        root.addStretch(1)

    @staticmethod
    def _open_folder(path) -> None:
        path = str(path)
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606 - abrir el explorador en una ruta propia de la app
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
