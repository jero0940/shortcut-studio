"""Página: ajustes, rutas de datos, iconos por defecto, atajos y mantenimiento."""
import logging
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QFormLayout, QGroupBox,
    QHBoxLayout, QMessageBox,
)

from app.core import config, icon_manager
from app.ui.dialogs.icon_picker import IconPickerDialog
from app.ui.widgets.icons import settings_icon, settings_icon_location

log = logging.getLogger(__name__)


class SettingsPage(QWidget):
    icons_changed = Signal()

    def __init__(self, settings, apps_provider=None, parent=None):
        super().__init__(parent)
        self.settings = settings
        self._apps_provider = apps_provider
        self._previews: dict[str, tuple[QLabel, QLabel]] = {}
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)

        title = QLabel("Ajustes")
        title.setObjectName("PageTitle")
        subtitle = QLabel(f"{config.APP_NAME} — versión {config.VERSION} · tema blanco y negro")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        # ---- iconos por defecto ----
        icons_box = QGroupBox("Iconos por defecto")
        icons_form = QFormLayout(icons_box)
        icons_form.setSpacing(8)

        hint = QLabel(
            "Por defecto se usa el icono que Windows asigna a un archivo .dll, "
            "tanto para Shortcut Studio como para los accesos nuevos. "
            "Puedes elegir cualquier icono de cualquier .exe, .dll o .ico.")
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        icons_form.addRow(hint)

        icons_form.addRow("Icono de Shortcut Studio:",
                          self._icon_row("app", "icono de la aplicación"))
        icons_form.addRow("Icono de los accesos nuevos:",
                          self._icon_row("shortcut", "icono de los accesos"))

        reset_btn = QPushButton("Restablecer al icono de archivo .dll")
        reset_btn.clicked.connect(self._reset_icons)
        icons_form.addRow(reset_btn)
        root.addWidget(icons_box)

        # ---- datos ----
        box = QGroupBox("Datos de la aplicación")
        form = QFormLayout(box)
        form.setSpacing(8)
        form.addRow("Carpeta de datos:", QLabel(str(config.DATA_DIR)))
        form.addRow("Perfiles guardados:", QLabel(str(config.PROFILES_FILE)))
        form.addRow("Preferencias:", QLabel(str(config.SETTINGS_FILE)))
        form.addRow("Biblioteca de iconos:", QLabel(str(config.ICONS_DIR)))
        form.addRow("Registro de errores:", QLabel(str(config.LOG_FILE)))

        buttons = QHBoxLayout()
        open_data_btn = QPushButton("Abrir carpeta de datos")
        open_data_btn.clicked.connect(lambda: self._open_folder(config.DATA_DIR))
        open_desktop_btn = QPushButton("Abrir escritorio")
        open_desktop_btn.clicked.connect(lambda: self._open_folder(config.desktop_dir()))
        open_logs_btn = QPushButton("Abrir registros")
        open_logs_btn.clicked.connect(lambda: self._open_folder(config.LOGS_DIR))
        buttons.addWidget(open_data_btn)
        buttons.addWidget(open_desktop_btn)
        buttons.addWidget(open_logs_btn)
        buttons.addStretch(1)
        form.addRow(buttons)

        regen_btn = QPushButton("Regenerar iconos integrados")
        regen_btn.clicked.connect(self._regenerate_icons)
        form.addRow(regen_btn)
        root.addWidget(box)

        # ---- atajos ----
        keys_box = QGroupBox("Atajos de teclado")
        keys_form = QFormLayout(keys_box)
        keys_form.setSpacing(6)
        for keys, action in (
            ("Ctrl+F", "Buscar aplicación o perfil"),
            ("F5", "Volver a detectar aplicaciones"),
            ("Ctrl+Enter", "Crear el acceso o guardar los cambios"),
            ("Ctrl+1 / Ctrl+2 / Ctrl+3", "Cambiar de página"),
            ("Esc", "Cancelar la edición en curso"),
            ("Arrastrar un .exe o .lnk", "Rellenar el destino automáticamente"),
        ):
            keys_form.addRow(QLabel(keys), QLabel(action))
        root.addWidget(keys_box)

        root.addStretch(1)
        self._refresh_previews()

    # ---------- iconos por defecto ----------
    def _icon_row(self, prefix: str, description: str) -> QWidget:
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        preview = QLabel()
        preview.setObjectName("CardIcon")
        preview.setFixedSize(40, 40)
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(preview)

        name = QLabel("")
        name.setObjectName("Hint")
        name.setWordWrap(True)
        lay.addWidget(name, stretch=1)

        choose = QPushButton("Elegir…")
        choose.setToolTip(f"Elegir el {description}")
        choose.clicked.connect(lambda _checked=False, p=prefix: self._choose_icon(p))
        lay.addWidget(choose)

        self._previews[prefix] = (preview, name)
        return row

    def _refresh_previews(self):
        for prefix, (preview, name) in self._previews.items():
            icon = settings_icon(self.settings, prefix, 40)
            if icon.isNull():
                preview.clear()
                preview.setText("—")
            else:
                preview.setText("")
                preview.setPixmap(icon.pixmap(40, 40))
            path, index = settings_icon_location(self.settings, prefix)
            if self.settings.get(f"{prefix}_icon_path"):
                name.setText(f"{Path(path).name} · índice {index}")
                name.setToolTip(path)
            else:
                name.setText("Icono de archivo .dll (sistema)")

    def _choose_icon(self, prefix: str):
        apps = self._apps_provider() if self._apps_provider else []
        path, index = settings_icon_location(self.settings, prefix)
        dlg = IconPickerDialog(apps, path, index, self)
        if not dlg.exec():
            return
        self.settings.set(f"{prefix}_icon_path", dlg.result_path)
        self.settings.set(f"{prefix}_icon_index", dlg.result_index)
        self._refresh_previews()
        self.icons_changed.emit()

    def _reset_icons(self):
        for prefix in ("app", "shortcut"):
            self.settings.set(f"{prefix}_icon_path", "")
            self.settings.set(f"{prefix}_icon_index", 0)
        self._refresh_previews()
        self.icons_changed.emit()

    def _regenerate_icons(self):
        try:
            for path in config.ICONS_DIR.glob("*.ico"):
                if path.stem in icon_manager.BUILDERS:
                    path.unlink()
            icons = icon_manager.ensure_builtin_icons(config.ICONS_DIR)
        except OSError as e:
            log.exception("No se pudieron regenerar los iconos")
            QMessageBox.warning(self, "Iconos", f"No se pudieron regenerar: {e}")
            return
        QMessageBox.information(
            self, "Iconos",
            f"Se han regenerado {len(icons)} iconos integrados en blanco y negro.")

    @staticmethod
    def _open_folder(path) -> None:
        path = str(path)
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606 - abrir el explorador en una ruta propia de la app
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
