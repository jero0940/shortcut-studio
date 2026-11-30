"""Página: ajustes, rutas de datos, iconos por defecto, camuflaje, atajos y mantenimiento."""
import logging
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QFormLayout, QGroupBox,
    QHBoxLayout, QMessageBox, QComboBox, QScrollArea, QFrame,
)

from app.core import config, icon_manager
from app.core.camouflage import CAMOUFLAGE_NAMES
from app.core.settings_store import SettingsStore
from app.ui.dialogs.icon_picker import IconPickerDialog
from app.ui.widgets.icons import settings_icon, settings_icon_location

log = logging.getLogger(__name__)


class SettingsPage(QWidget):
    icons_changed = Signal()
    camouflage_changed = Signal()

    def __init__(self, settings, apps_provider=None, parent=None):
        super().__init__(parent)
        self.settings = settings
        self._apps_provider = apps_provider
        self._previews: dict[str, tuple[QLabel, QLabel]] = {}
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)

        root = QVBoxLayout(content)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)

        title = QLabel("Ajustes")
        title.setObjectName("PageTitle")
        subtitle = QLabel(f"{config.APP_NAME} — versión {config.VERSION} · tema blanco y negro")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        # ---- camuflaje ----
        camo_box = QGroupBox("Camuflaje de proceso")
        camo_form = QFormLayout(camo_box)
        camo_form.setSpacing(8)

        camo_hint = QLabel(
            "Al elegir un nombre, la app se copia con ese nombre y se relanza "
            "automáticamente. En el Administrador de tareas aparecerá como un proceso "
            "real de Windows. La copia se guarda en la carpeta de datos de la app.")
        camo_hint.setObjectName("Hint")
        camo_hint.setWordWrap(True)
        camo_form.addRow(camo_hint)

        self.camo_combo = QComboBox()
        self.camo_combo.addItem("Ninguno (desactivado)", "")
        for name in sorted(CAMOUFLAGE_NAMES):
            self.camo_combo.addItem(name, name)
        current = self.settings.get("camouflage_name", "")
        idx = self.camo_combo.findData(current)
        if idx >= 0:
            self.camo_combo.setCurrentIndex(idx)
        self.camo_combo.currentIndexChanged.connect(self._on_camouflage_changed)
        camo_form.addRow("Camuflar como:", self.camo_combo)

        self.camo_status = QLabel("")
        self.camo_status.setObjectName("Hint")
        self.camo_status.setWordWrap(True)
        camo_form.addRow(self.camo_status)
        root.addWidget(camo_box)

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
        self._refresh_camo_status()

    # ---------- camuflaje ----------
    def _on_camouflage_changed(self, index: int):
        name = self.camo_combo.itemData(index) or ""
        self.settings.set("camouflage_name", name)
        self._refresh_camo_status()
        self.camouflage_changed.emit()

    def _refresh_camo_status(self):
        name = self.settings.get("camouflage_name", "")
        from app.core.camouflage import is_camouflaged, current_exe_name, compiled_exe_path
        if not name:
            self.camo_status.setText("Camuflaje desactivado. La app se ejecuta con "
                                     f"el nombre «{current_exe_name()}».")
            return
        if not compiled_exe_path():
            self.camo_status.setText(
                "⚠️ No se encontró ShortcutStudio.exe compilado. "
                "Primero compila la app con PyInstaller para poder usar el camuflaje.")
            return
        if is_camouflaged(name):
            self.camo_status.setText(
                f"✅ Activado — el proceso actual aparece como «{name}» "
                f"(se relanzó automáticamente al guardar).")
        else:
            self.camo_status.setText(
                f"Pendiente de aplicar. Haz clic en «Sí» cuando se pregunte "
                f"para relanzar como «{name}».")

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
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)