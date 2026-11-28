"""Página: seleccionar programa y crear un acceso directo personalizado."""
import logging
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QComboBox, QScrollArea, QGridLayout, QSpinBox, QGroupBox,
    QFormLayout, QMessageBox,
)

from app.core import config, icon_manager
from app.core.app_scanner import scan_installed_apps
from app.core.models import AppInfo, ShortcutProfile, WINDOW_STYLES
from app.core.shortcut_manager import create_shortcut, unique_lnk_path
from app.core.validation import (
    ValidationError, validate_target, validate_name, validate_arguments,
    validate_description, validate_icon, validate_output_dir, validate_working_dir,
)

log = logging.getLogger(__name__)


class _ScanWorker(QThread):
    done = Signal(list)
    failed = Signal(str)

    def run(self):
        try:
            apps = scan_installed_apps()
            self.done.emit(apps)
        except Exception as e:  # noqa: BLE001 - mostrar cualquier fallo al usuario
            log.exception("Fallo al escanear aplicaciones instaladas")
            self.failed.emit(str(e))


class CreatePage(QWidget):
    profile_created = Signal(object)  # ShortcutProfile
    notify_success = Signal(str)
    notify_error = Signal(str)

    def __init__(self, storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self._selected_icon = ""
        self._scan_worker: _ScanWorker | None = None
        self._build_ui()

    # ---------- construcción de la interfaz ----------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Crear acceso directo")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Elige un programa y personaliza cómo se verá su acceso directo.")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        body = QHBoxLayout()
        body.setSpacing(20)
        root.addLayout(body, stretch=1)

        # ---- columna izquierda: detectar / elegir programa ----
        left = QVBoxLayout()
        left.setSpacing(10)
        row = QHBoxLayout()
        row.addWidget(QLabel("Aplicaciones detectadas", objectName="SectionLabel"))
        row.addStretch(1)
        self.rescan_btn = QPushButton("Actualizar lista")
        self.rescan_btn.clicked.connect(self._start_scan)
        row.addWidget(self.rescan_btn)
        left.addLayout(row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setSpacing(8)
        self.scroll_layout.addStretch(1)
        self.scroll.setWidget(self.scroll_content)
        left.addWidget(self.scroll, stretch=1)
        body.addLayout(left, stretch=5)

        # ---- columna derecha: formulario ----
        form_box = QGroupBox("Configuración del acceso")
        form = QFormLayout(form_box)
        form.setSpacing(10)

        self.target_edit = QLineEdit()
        browse_btn = QPushButton("Examinar…")
        browse_btn.clicked.connect(self._browse_target)
        target_row = QHBoxLayout()
        target_row.addWidget(self.target_edit)
        target_row.addWidget(browse_btn)
        form.addRow("Programa de destino:", target_row)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Ej. Herramienta del sistema")
        form.addRow("Nombre del acceso:", self.name_edit)

        self.description_edit = QLineEdit()
        form.addRow("Descripción:", self.description_edit)

        self.arguments_edit = QLineEdit()
        self.arguments_edit.setPlaceholderText("Argumentos opcionales de línea de comandos")
        form.addRow("Argumentos:", self.arguments_edit)

        self.working_dir_edit = QLineEdit()
        wd_btn = QPushButton("…")
        wd_btn.setFixedWidth(32)
        wd_btn.clicked.connect(self._browse_working_dir)
        wd_row = QHBoxLayout()
        wd_row.addWidget(self.working_dir_edit)
        wd_row.addWidget(wd_btn)
        form.addRow("Directorio de trabajo:", wd_row)

        self.style_combo = QComboBox()
        for value, label in WINDOW_STYLES.items():
            self.style_combo.addItem(label, value)
        form.addRow("Ejecutar como:", self.style_combo)

        # ---- icono ----
        icon_group = QVBoxLayout()
        icon_group.addWidget(QLabel("Icono", objectName="SectionLabel"))
        self.icon_grid_host = QWidget()
        self.icon_grid = QGridLayout(self.icon_grid_host)
        self.icon_grid.setSpacing(6)
        icon_group.addWidget(self.icon_grid_host)

        icon_btn_row = QHBoxLayout()
        custom_icon_btn = QPushButton("Usar icono (.ico/.exe/.dll)…")
        custom_icon_btn.clicked.connect(self._browse_icon_file)
        convert_icon_btn = QPushButton("Convertir imagen a icono…")
        convert_icon_btn.clicked.connect(self._convert_image_to_icon)
        icon_btn_row.addWidget(custom_icon_btn)
        icon_btn_row.addWidget(convert_icon_btn)
        icon_group.addLayout(icon_btn_row)

        self.icon_index_spin = QSpinBox()
        self.icon_index_spin.setRange(0, 999)
        idx_row = QHBoxLayout()
        idx_row.addWidget(QLabel("Índice de icono (para .exe/.dll):"))
        idx_row.addWidget(self.icon_index_spin)
        icon_group.addLayout(idx_row)

        self.icon_preview = QLabel("Sin icono seleccionado")
        self.icon_preview.setObjectName("Hint")
        icon_group.addWidget(self.icon_preview)
        form.addRow(icon_group)

        self.output_dir_edit = QLineEdit(str(config.desktop_dir())
                                          if hasattr(config, "desktop_dir") else "")
        out_btn = QPushButton("…")
        out_btn.setFixedWidth(32)
        out_btn.clicked.connect(self._browse_output_dir)
        out_row = QHBoxLayout()
        out_row.addWidget(self.output_dir_edit)
        out_row.addWidget(out_btn)
        form.addRow("Guardar en:", out_row)

        self.create_btn = QPushButton("Crear acceso")
        self.create_btn.setObjectName("PrimaryButton")
        self.create_btn.clicked.connect(self._on_create_clicked)
        form.addRow(self.create_btn)

        body.addWidget(form_box, stretch=4)

        self._load_icon_library()
        self._start_scan()

    # ---------- escaneo de aplicaciones ----------
    def _start_scan(self):
        self.rescan_btn.setEnabled(False)
        self.rescan_btn.setText("Buscando…")
        self._clear_app_cards()
        self._scan_worker = _ScanWorker()
        self._scan_worker.done.connect(self._on_scan_done)
        self._scan_worker.failed.connect(self._on_scan_failed)
        self._scan_worker.start()

    def _clear_app_cards(self):
        while self.scroll_layout.count() > 1:
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _on_scan_done(self, apps: list[AppInfo]):
        self.rescan_btn.setEnabled(True)
        self.rescan_btn.setText("Actualizar lista")
        from app.ui.widgets.app_card import AppCard
        for app_info in apps:
            card = AppCard(app_info.name, app_info.path, primary_label="Usar")
            card.primary_clicked.connect(lambda a=app_info: self._use_app(a))
            self.scroll_layout.insertWidget(self.scroll_layout.count() - 1, card)
        if not apps:
            empty = QLabel("No se detectaron aplicaciones. Usa 'Examinar…' para elegir un .exe.")
            empty.setObjectName("Hint")
            self.scroll_layout.insertWidget(0, empty)

    def _on_scan_failed(self, message: str):
        self.rescan_btn.setEnabled(True)
        self.rescan_btn.setText("Actualizar lista")
        self.notify_error.emit(f"No se pudo escanear aplicaciones: {message}")

    def _use_app(self, app_info: AppInfo):
        self.target_edit.setText(app_info.path)
        if not self.name_edit.text().strip():
            self.name_edit.setText(app_info.name)

    # ---------- icono ----------
    def _load_icon_library(self):
        while self.icon_grid.count():
            item = self.icon_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        icons = icon_manager.list_library(config.ICONS_DIR)
        for i, path in enumerate(icons):
            btn = QPushButton()
            btn.setIcon(QIcon(str(path)))
            btn.setIconSize(btn.iconSize() * 1.6)
            btn.setFixedSize(44, 44)
            btn.setToolTip(path.stem.capitalize())
            btn.clicked.connect(lambda _, p=path: self._pick_icon(str(p)))
            self.icon_grid.addWidget(btn, i // 6, i % 6)

    def _pick_icon(self, path: str, index: int = 0):
        self._selected_icon = path
        self.icon_index_spin.setValue(index)
        self.icon_preview.setText(f"Icono: {Path(path).name}")

    def _browse_icon_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecciona un icono", "", "Iconos (*.ico *.exe *.dll)")
        if path:
            self._pick_icon(path)

    def _convert_image_to_icon(self):
        src, _ = QFileDialog.getOpenFileName(
            self, "Selecciona una imagen", "", "Imágenes (*.png *.jpg *.jpeg *.bmp)")
        if not src:
            return
        dest, _ = QFileDialog.getSaveFileName(
            self, "Guardar icono como", str(config.ICONS_DIR / "personalizado.ico"),
            "Icono (*.ico)")
        if not dest:
            return
        try:
            icon_manager.convert_image_to_ico(src, dest)
            self._load_icon_library()
            self._pick_icon(dest)
            self.notify_success.emit("Imagen convertida a icono correctamente.")
        except Exception as e:  # noqa: BLE001
            log.exception("Fallo al convertir imagen a icono")
            self.notify_error.emit(f"No se pudo convertir la imagen: {e}")

    # ---------- diálogos de archivo ----------
    def _browse_target(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecciona el programa", "", "Ejecutables y accesos (*.exe *.lnk)")
        if path:
            self.target_edit.setText(path)
            if not self.name_edit.text().strip():
                self.name_edit.setText(Path(path).stem)

    def _browse_working_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Selecciona el directorio de trabajo")
        if d:
            self.working_dir_edit.setText(d)

    def _browse_output_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Selecciona dónde guardar el acceso")
        if d:
            self.output_dir_edit.setText(d)

    # ---------- creación ----------
    def _on_create_clicked(self):
        try:
            target = validate_target(self.target_edit.text())
            name = validate_name(self.name_edit.text())
            description = validate_description(self.description_edit.text())
            arguments = validate_arguments(self.arguments_edit.text())
            working_dir = validate_working_dir(self.working_dir_edit.text())
            icon_path, icon_index = validate_icon(self._selected_icon,
                                                   self.icon_index_spin.value())
            output_dir = validate_output_dir(self.output_dir_edit.text())

            profile = ShortcutProfile(
                name=name, target=target, description=description,
                arguments=arguments, working_dir=working_dir,
                icon_path=icon_path, icon_index=icon_index,
                window_style=self.style_combo.currentData(),
                original_name=Path(target).stem,
            )
            lnk_path = unique_lnk_path(output_dir, name)
            create_shortcut(profile, lnk_path)
            profile.lnk_path = str(lnk_path)

            self.storage.add(profile)
            self.profile_created.emit(profile)
            self.notify_success.emit(f'Acceso "{name}" creado en {output_dir}.')
        except ValidationError as e:
            self.notify_error.emit(str(e))
        except Exception as e:  # noqa: BLE001
            log.exception("Fallo al crear el acceso directo")
            self.notify_error.emit(f"No se pudo crear el acceso: {e}")
