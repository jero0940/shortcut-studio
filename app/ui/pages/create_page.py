"""Página: seleccionar programa y crear (o editar) un acceso directo personalizado."""
import logging
from pathlib import Path

import pythoncom
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QComboBox, QScrollArea, QGridLayout, QSpinBox, QGroupBox,
    QFormLayout, QFrame,
)

from app.core import config, icon_manager
from app.core.app_scanner import scan_installed_apps
from app.core.models import AppInfo, ShortcutProfile, WINDOW_STYLES
from app.core.shortcut_manager import (
    create_shortcut, unique_lnk_path, open_shortcut, reveal_in_explorer,
)
from app.core.validation import (
    ValidationError, validate_target, validate_name, validate_arguments,
    validate_description, validate_icon, validate_output_dir, validate_working_dir,
)
from app.ui.dialogs.icon_picker import IconPickerDialog
from app.ui.widgets.app_card import AppCard
from app.ui.widgets.icons import (
    icon_at, file_icon, settings_icon_location,
)

log = logging.getLogger(__name__)


class _ScanWorker(QThread):
    done = Signal(list)
    failed = Signal(str)

    def run(self):
        # COM es por hilo: sin esto, WScript.Shell falla dentro del QThread.
        pythoncom.CoInitialize()
        try:
            apps = scan_installed_apps()
            self.done.emit(apps)
        except Exception as e:  # noqa: BLE001 - mostrar cualquier fallo al usuario
            log.exception("Fallo al escanear aplicaciones instaladas")
            self.failed.emit(str(e))
        finally:
            pythoncom.CoUninitialize()


class CreatePage(QWidget):
    profile_saved = Signal(object)  # ShortcutProfile creado o actualizado
    notify_success = Signal(str)
    notify_error = Signal(str)

    def __init__(self, storage, settings, parent=None):
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self._selected_icon = ""
        self._icon_index = 0
        self._custom_icon = False
        self._icon_mode = "default"   # "default" (.dll) | "target" | "custom"
        self._editing: ShortcutProfile | None = None
        self._apps: list[AppInfo] = []
        self._cards: list[tuple[AppCard, str]] = []
        self._scan_worker: _ScanWorker | None = None
        self._last_lnk = ""
        self.setAcceptDrops(True)
        self._build_ui()
        self._install_shortcuts()

    @property
    def apps(self) -> list[AppInfo]:
        return list(self._apps)

    # ---------- construcción de la interfaz ----------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(12)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title = QLabel("Crear acceso directo")
        self.title.setObjectName("PageTitle")
        self.subtitle = QLabel(
            "Elige un programa y personaliza cómo se verá su acceso directo.")
        self.subtitle.setObjectName("PageSubtitle")
        titles.addWidget(self.title)
        titles.addWidget(self.subtitle)
        head.addLayout(titles, stretch=1)

        self.edit_bar = QWidget()
        edit_row = QHBoxLayout(self.edit_bar)
        edit_row.setContentsMargins(0, 0, 0, 0)
        self.edit_lbl = QLabel("")
        self.edit_lbl.setObjectName("OkLabel")
        cancel_btn = QPushButton("Cancelar edición")
        cancel_btn.clicked.connect(self.cancel_edit)
        edit_row.addWidget(self.edit_lbl)
        edit_row.addWidget(cancel_btn)
        self.edit_bar.setVisible(False)
        head.addWidget(self.edit_bar)
        root.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(18)
        root.addLayout(body, stretch=1)

        # ---- columna izquierda: detectar / elegir programa ----
        left = QVBoxLayout()
        left.setSpacing(8)
        row = QHBoxLayout()
        row.addWidget(QLabel("Aplicaciones detectadas", objectName="SectionLabel"))
        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("Hint")
        row.addWidget(self.count_lbl)
        row.addStretch(1)
        self.rescan_btn = QPushButton("Actualizar (F5)")
        self.rescan_btn.clicked.connect(self._start_scan)
        row.addWidget(self.rescan_btn)
        left.addLayout(row)

        self.search = QLineEdit()
        self.search.setObjectName("SearchBox")
        self.search.setPlaceholderText("Buscar aplicación…  (Ctrl+F)")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter_apps)
        left.addWidget(self.search)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(0, 0, 6, 0)
        self.scroll_layout.setSpacing(8)
        self.empty_lbl = QLabel("No hay aplicaciones que coincidan. Prueba otro texto "
                                "o arrastra un .exe a la ventana.")
        self.empty_lbl.setObjectName("Hint")
        self.empty_lbl.setWordWrap(True)
        self.scroll_layout.addWidget(self.empty_lbl)
        self.scroll_layout.addStretch(1)
        self.scroll.setWidget(self.scroll_content)
        left.addWidget(self.scroll, stretch=1)
        body.addLayout(left, stretch=5)

        # ---- columna derecha: formulario ----
        form_scroll = QScrollArea()
        form_scroll.setWidgetResizable(True)
        form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        form_scroll.setMinimumWidth(380)
        form_host = QWidget()
        form_col = QVBoxLayout(form_host)
        form_col.setContentsMargins(0, 0, 6, 0)
        form_col.setSpacing(10)

        form_box = QGroupBox("Configuración del acceso")
        form = QFormLayout(form_box)
        form.setSpacing(9)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.target_edit = QLineEdit()
        self.target_edit.setPlaceholderText("Arrastra un .exe aquí o usa «Examinar…»")
        self.target_edit.editingFinished.connect(self._on_target_edited)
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
        self.description_edit.setPlaceholderText("Opcional: texto que verás en Propiedades")
        form.addRow("Descripción:", self.description_edit)

        self.arguments_edit = QLineEdit()
        self.arguments_edit.setPlaceholderText("Opcional: argumentos de línea de comandos")
        form.addRow("Argumentos:", self.arguments_edit)

        self.working_dir_edit = QLineEdit()
        self.working_dir_edit.setPlaceholderText("Por defecto, la carpeta del programa")
        wd_btn = QPushButton("…")
        wd_btn.setFixedWidth(34)
        wd_btn.clicked.connect(self._browse_working_dir)
        wd_row = QHBoxLayout()
        wd_row.addWidget(self.working_dir_edit)
        wd_row.addWidget(wd_btn)
        form.addRow("Directorio de trabajo:", wd_row)

        self.style_combo = QComboBox()
        for value, label in WINDOW_STYLES.items():
            self.style_combo.addItem(label, value)
        form.addRow("Ventana:", self.style_combo)

        form_col.addWidget(form_box)

        # ---- icono ----
        icon_box = QGroupBox("Icono")
        icon_lay = QVBoxLayout(icon_box)
        icon_lay.setSpacing(8)

        preview_row = QHBoxLayout()
        self.icon_preview = QLabel()
        self.icon_preview.setObjectName("CardIcon")
        self.icon_preview.setFixedSize(64, 64)
        self.icon_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_row.addWidget(self.icon_preview)

        preview_text = QVBoxLayout()
        preview_text.setSpacing(2)
        self.icon_name_lbl = QLabel("Icono del programa")
        self.icon_name_lbl.setObjectName("OkLabel")
        self.icon_source_lbl = QLabel("Se usa el primer icono del .exe")
        self.icon_source_lbl.setObjectName("Hint")
        self.icon_source_lbl.setWordWrap(True)
        preview_text.addWidget(self.icon_name_lbl)
        preview_text.addWidget(self.icon_source_lbl)
        preview_row.addLayout(preview_text, stretch=1)

        idx_row = QHBoxLayout()
        idx_row.addWidget(QLabel("Índice:"))
        self.icon_index_spin = QSpinBox()
        self.icon_index_spin.setRange(0, 999)
        self.icon_index_spin.valueChanged.connect(self._on_index_spin)
        idx_row.addWidget(self.icon_index_spin)
        idx_row.addStretch(1)
        preview_text.addLayout(idx_row)
        icon_lay.addLayout(preview_row)

        icon_btns = QHBoxLayout()
        pick_btn = QPushButton("Elegir icono…")
        pick_btn.setObjectName("PrimaryButton")
        pick_btn.clicked.connect(self._choose_icon)
        target_icon_btn = QPushButton("Icono del programa")
        target_icon_btn.clicked.connect(self._use_target_icon)
        icon_btns.addWidget(pick_btn)
        icon_btns.addWidget(target_icon_btn)
        icon_btns.addStretch(1)
        icon_lay.addLayout(icon_btns)

        convert_row = QHBoxLayout()
        convert_btn = QPushButton("Desde imagen…")
        convert_btn.clicked.connect(self._convert_image_to_icon)
        convert_row.addWidget(convert_btn)
        convert_row.addStretch(1)
        icon_lay.addLayout(convert_row)

        lib_lbl = QLabel("Biblioteca integrada (blanco y negro)", objectName="Hint")
        icon_lay.addWidget(lib_lbl)
        self.icon_grid_host = QWidget()
        self.icon_grid = QGridLayout(self.icon_grid_host)
        self.icon_grid.setSpacing(4)
        self.icon_grid.setContentsMargins(0, 0, 0, 0)
        icon_lay.addWidget(self.icon_grid_host)

        form_col.addWidget(icon_box)

        self.output_dir_edit = QLineEdit(
            self.settings.get("last_output_dir") or str(config.desktop_dir()))
        out_btn = QPushButton("…")
        out_btn.setFixedWidth(34)
        out_btn.clicked.connect(self._browse_output_dir)
        out_row = QHBoxLayout()
        out_row.addWidget(self.output_dir_edit)
        out_row.addWidget(out_btn)
        out_box = QGroupBox("Destino")
        out_form = QFormLayout(out_box)
        out_form.addRow("Guardar en:", out_row)
        form_col.addWidget(out_box)

        self.error_lbl = QLabel("")
        self.error_lbl.setObjectName("ErrorLabel")
        self.error_lbl.setWordWrap(True)
        self.error_lbl.setVisible(False)
        form_col.addWidget(self.error_lbl)

        self.create_btn = QPushButton("Crear acceso")
        self.create_btn.setObjectName("PrimaryButton")
        self.create_btn.setToolTip("Ctrl+Enter")
        self.create_btn.clicked.connect(self._on_create_clicked)
        form_col.addWidget(self.create_btn)

        # ---- resultado ----
        self.result_box = QFrame()
        self.result_box.setObjectName("Card")
        result_lay = QVBoxLayout(self.result_box)
        result_lay.setContentsMargins(14, 12, 14, 12)
        result_lay.setSpacing(8)
        self.result_title = QLabel("")
        self.result_title.setObjectName("OkLabel")
        self.result_path_lbl = QLabel("")
        self.result_path_lbl.setObjectName("Hint")
        self.result_path_lbl.setWordWrap(True)
        result_lay.addWidget(self.result_title)
        result_lay.addWidget(self.result_path_lbl)
        result_btns = QHBoxLayout()
        open_btn = QPushButton("Abrir acceso")
        open_btn.clicked.connect(self._open_last)
        folder_btn = QPushButton("Abrir carpeta")
        folder_btn.clicked.connect(self._reveal_last)
        result_btns.addWidget(open_btn)
        result_btns.addWidget(folder_btn)
        result_btns.addStretch(1)
        result_lay.addLayout(result_btns)
        self.result_box.setVisible(False)
        form_col.addWidget(self.result_box)

        form_col.addStretch(1)
        form_scroll.setWidget(form_host)
        body.addWidget(form_scroll, stretch=4)

        self._load_icon_library()
        self._set_default_icon()
        self._start_scan()

    def _install_shortcuts(self):
        for keys, slot in (
            ("Ctrl+Return", self._on_create_clicked),
            ("Ctrl+Enter", self._on_create_clicked),
            ("Ctrl+F", self._focus_search),
            ("F5", self._start_scan),
            ("Escape", self._escape),
        ):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.activated.connect(slot)

    def _escape(self):
        if self._editing:
            self.cancel_edit()

    def _focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    # ---------- escaneo de aplicaciones ----------
    def _start_scan(self):
        if self._scan_worker is not None and self._scan_worker.isRunning():
            return
        self.rescan_btn.setEnabled(False)
        self.rescan_btn.setText("Buscando…")
        self._scan_worker = _ScanWorker()
        self._scan_worker.done.connect(self._on_scan_done)
        self._scan_worker.failed.connect(self._on_scan_failed)
        self._scan_worker.start()

    def shutdown(self):
        """Detiene el escaneo en segundo plano antes de cerrar la ventana."""
        worker = self._scan_worker
        self._scan_worker = None
        if worker is not None and worker.isRunning():
            worker.requestInterruption()
            if not worker.wait(8000):
                log.warning("El escaneo de aplicaciones no terminó a tiempo")
                worker.terminate()
                worker.wait(1000)

    def _clear_app_cards(self):
        for card, _ in self._cards:
            card.deleteLater()
        self._cards.clear()
        # El layout es: empty_lbl (0), tarjetas, stretch (último).
        while self.scroll_layout.count() > 2:
            item = self.scroll_layout.takeAt(1)
            if item.widget() and item.widget() is not self.empty_lbl:
                item.widget().deleteLater()

    def _on_scan_done(self, apps: list[AppInfo]):
        self.rescan_btn.setEnabled(True)
        self.rescan_btn.setText("Actualizar (F5)")
        self._apps = list(apps)
        self.count_lbl.setText(f"{len(apps)}")
        self._clear_app_cards()
        for app_info in apps:
            card = AppCard(app_info.name, app_info.path,
                           icon=file_icon(app_info.path),
                           primary_label="Usar")
            card.primary_clicked.connect(lambda a=app_info: self._use_app(a))
            hay = f"{app_info.name} {app_info.path}".casefold()
            self._cards.append((card, hay))
            self.scroll_layout.insertWidget(self.scroll_layout.count() - 1, card)
        self._filter_apps(self.search.text())

    def _on_scan_failed(self, message: str):
        self.rescan_btn.setEnabled(True)
        self.rescan_btn.setText("Actualizar (F5)")
        self.notify_error.emit(f"No se pudo escanear aplicaciones: {message}")

    def _filter_apps(self, text: str):
        needle = (text or "").strip().casefold()
        visible = 0
        for card, hay in self._cards:
            match = not needle or needle in hay
            card.setVisible(match)
            visible += 1 if match else 0
        self.empty_lbl.setVisible(visible == 0)

    def _use_app(self, app_info: AppInfo):
        self.target_edit.setText(app_info.path)
        self.name_edit.setText(app_info.name)
        if self._icon_mode == "target":
            self._set_icon(app_info.path, 0, custom=False)

    # ---------- destino ----------
    def _apply_target(self, path: str):
        self.target_edit.setText(path)
        if not self.name_edit.text().strip():
            self.name_edit.setText(Path(path).stem)
        if self._icon_mode == "target":
            self._set_icon(path, 0, custom=False)

    def _on_target_edited(self):
        text = self.target_edit.text().strip()
        if self._icon_mode == "target" and Path(text).is_file():
            self._set_icon(text, 0, custom=False)
        if not self.name_edit.text().strip() and Path(text).is_file():
            self.name_edit.setText(Path(text).stem)

    def _browse_target(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecciona el programa", "",
            "Ejecutables y accesos (*.exe *.lnk);;Todos (*.*)")
        if path:
            self._apply_target(path)

    # ---------- iconos ----------
    def _load_icon_library(self):
        while self.icon_grid.count():
            item = self.icon_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        icons = icon_manager.list_library(config.ICONS_DIR)
        for i, path in enumerate(icons):
            btn = QPushButton()
            btn.setObjectName("IconChoice")
            btn.setIcon(QIcon(str(path)))
            btn.setIconSize(btn.iconSize() * 1.4)
            btn.setFixedSize(38, 38)
            btn.setToolTip(path.stem.capitalize())
            btn.clicked.connect(lambda _, p=path: self._set_icon(str(p), 0))
            self.icon_grid.addWidget(btn, i // 8, i % 8)

    def _set_icon(self, path: str, index: int = 0, custom: bool = True):
        self._selected_icon = path if path else ""
        self._icon_index = max(0, int(index))
        self._custom_icon = bool(path) and custom
        self._icon_mode = "custom" if self._custom_icon else "target"
        self.icon_index_spin.blockSignals(True)
        self.icon_index_spin.setValue(self._icon_index)
        self.icon_index_spin.blockSignals(False)
        if path:
            self.icon_name_lbl.setText(Path(path).name)
            self.icon_source_lbl.setText(
                f"Índice {self._icon_index} de {path}" if self._custom_icon else
                "Icono incrustado del programa")
        else:
            self.icon_name_lbl.setText("Sin icono")
            self.icon_source_lbl.setText("Se usará el icono del programa de destino")
        self._update_icon_preview()

    def _set_default_icon(self):
        """Aplica el icono por defecto configurado (de un archivo .dll)."""
        path, index = settings_icon_location(self.settings, "shortcut")
        if path:
            self._set_icon(path, index, custom=True)
            self._icon_mode = "default"
            self.icon_name_lbl.setText("Icono de archivo .dll")
            self.icon_source_lbl.setText(
                "Icono por defecto de Windows para un archivo .dll. "
                "Puedes cambiarlo en Ajustes.")
        else:
            self._set_icon("", 0, custom=False)
            self._icon_mode = "default"

    def refresh_default_icon(self):
        """Actualiza la vista previa si se está usando el icono por defecto."""
        if self._icon_mode == "default":
            self._set_default_icon()

    def _on_index_spin(self, value: int):
        self._icon_index = value
        if self._selected_icon:
            self._custom_icon = True
            self._icon_mode = "custom"
        self._update_icon_preview()

    def _current_icon(self) -> tuple[str, int]:
        if self._selected_icon:
            return self._selected_icon, self._icon_index
        target = self.target_edit.text().strip()
        if target and Path(target).is_file():
            return target, 0
        return "", 0

    def _update_icon_preview(self):
        path, index = self._current_icon()
        icon = icon_at(path, index, 64) if path else QIcon()
        if icon.isNull():
            self.icon_preview.clear()
            self.icon_preview.setText("—")
        else:
            self.icon_preview.setText("")
            self.icon_preview.setPixmap(icon.pixmap(64, 64))

    def _choose_icon(self):
        target = self.target_edit.text().strip()
        start = self._selected_icon or target
        dlg = IconPickerDialog(self._apps, start, self._icon_index, self)
        if dlg.exec():
            self._set_icon(dlg.result_path, dlg.result_index)

    def _use_target_icon(self):
        target = self.target_edit.text().strip()
        if not Path(target).is_file():
            self._show_error("Selecciona primero un programa de destino válido.")
            return
        self._set_icon(target, 0, custom=False)

    def _convert_image_to_icon(self):
        src, _ = QFileDialog.getOpenFileName(
            self, "Selecciona una imagen", "",
            "Imágenes (*.png *.jpg *.jpeg *.bmp *.gif *.webp)")
        if not src:
            return
        stem = Path(src).stem[:40]
        dest = config.ICONS_DIR / f"personalizado-{stem}.ico"
        n = 2
        while dest.exists():
            dest = config.ICONS_DIR / f"personalizado-{stem}-{n}.ico"
            n += 1
        try:
            icon_manager.convert_image_to_ico(src, dest)
            self._load_icon_library()
            self._set_icon(str(dest), 0)
            self.notify_success.emit("Imagen convertida a icono correctamente.")
        except Exception as e:  # noqa: BLE001
            log.exception("Fallo al convertir imagen a icono")
            self._show_error(f"No se pudo convertir la imagen: {e}")

    # ---------- diálogos de carpeta ----------
    def _browse_working_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Selecciona el directorio de trabajo")
        if d:
            self.working_dir_edit.setText(d)

    def _browse_output_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Selecciona dónde guardar el acceso")
        if d:
            self.output_dir_edit.setText(d)

    # ---------- mensajes ----------
    def _show_error(self, message: str):
        self.error_lbl.setText(message or "")
        self.error_lbl.setVisible(bool(message))
        if message:
            self.notify_error.emit(message)

    def _show_result(self, profile: ShortcutProfile, created: bool):
        name = Path(profile.lnk_path).name
        self.result_title.setText(
            f'Acceso "{profile.name}" creado.' if created else
            f'Cambios guardados en "{profile.name}".')
        self.result_path_lbl.setText(profile.lnk_path)
        self.result_box.setVisible(True)

    def _open_last(self):
        try:
            open_shortcut(self._last_lnk)
        except (ValidationError, OSError) as e:
            self._show_error(str(e))

    def _reveal_last(self):
        try:
            reveal_in_explorer(self._last_lnk)
        except (ValidationError, OSError) as e:
            self._show_error(str(e))

    # ---------- crear / editar ----------
    def start_edit(self, profile: ShortcutProfile):
        self._editing = profile
        self.title.setText("Editar acceso directo")
        self.subtitle.setText("Cambia lo que quieras y guarda: el .lnk se actualiza en su sitio.")
        self.edit_bar.setVisible(True)
        self.edit_lbl.setText(f"Editando: {profile.name}")
        self.create_btn.setText("Guardar cambios")
        self.result_box.setVisible(False)
        self._show_error("")

        self.target_edit.setText(profile.target)
        self.name_edit.setText(profile.name)
        self.description_edit.setText(profile.description)
        self.arguments_edit.setText(profile.arguments)
        self.working_dir_edit.setText(profile.working_dir)
        idx = self.style_combo.findData(profile.window_style)
        self.style_combo.setCurrentIndex(idx if idx >= 0 else 0)
        if profile.lnk_path:
            self.output_dir_edit.setText(str(Path(profile.lnk_path).parent))
        if profile.icon_path:
            self._set_icon(profile.icon_path, profile.icon_index, custom=True)
        else:
            self._set_default_icon()

    def cancel_edit(self, keep_result: bool = False):
        self._editing = None
        self.title.setText("Crear acceso directo")
        self.subtitle.setText(
            "Elige un programa y personaliza cómo se verá su acceso directo.")
        self.edit_bar.setVisible(False)
        self.create_btn.setText("Crear acceso")
        if not keep_result:
            self.result_box.setVisible(False)
        self._clear_form()

    def _clear_form(self):
        self.target_edit.clear()
        self.name_edit.clear()
        self.description_edit.clear()
        self.arguments_edit.clear()
        self.working_dir_edit.clear()
        self.style_combo.setCurrentIndex(0)
        self._set_default_icon()
        self._show_error("")

    def _on_create_clicked(self):
        self.error_lbl.setVisible(False)
        try:
            target = validate_target(self.target_edit.text())
            name = validate_name(self.name_edit.text())
            description = validate_description(self.description_edit.text())
            arguments = validate_arguments(self.arguments_edit.text())
            working_dir = validate_working_dir(self.working_dir_edit.text())
            icon_path, icon_index = validate_icon(self._selected_icon,
                                                  self._icon_index)
            output_dir = validate_output_dir(self.output_dir_edit.text())
        except ValidationError as e:
            self._show_error(str(e))
            return

        was_editing = self._editing is not None
        profile = self._editing or ShortcutProfile(name=name, target=target)
        profile.name = name
        profile.target = target
        profile.description = description
        profile.arguments = arguments
        profile.working_dir = working_dir
        profile.icon_path = icon_path
        profile.icon_index = icon_index
        profile.window_style = self.style_combo.currentData()
        if not profile.original_name:
            profile.original_name = Path(target).stem

        old_path = Path(profile.lnk_path) if profile.lnk_path else None
        try:
            if old_path and old_path.is_file():
                new_path = (old_path if old_path.stem == name
                            else unique_lnk_path(old_path.parent, name))
            else:
                new_path = unique_lnk_path(output_dir, name)

            create_shortcut(profile, new_path)
            if old_path and old_path.is_file() and old_path != new_path:
                try:
                    old_path.unlink()
                except OSError:
                    log.warning("No se pudo borrar el .lnk antiguo %s", old_path)

            profile.lnk_path = str(new_path)
            if was_editing:
                self.storage.update(profile)
            else:
                self.storage.add(profile)
        except ValidationError as e:
            self._show_error(str(e))
            return
        except Exception as e:  # noqa: BLE001
            log.exception("Fallo al crear el acceso directo")
            self._show_error(f"No se pudo crear el acceso: {e}")
            return

        self.settings.set("last_output_dir", str(output_dir))
        self._last_lnk = str(new_path)
        self._show_result(profile, created=not was_editing)
        self.notify_success.emit(
            f'Acceso "{name}" guardado en {new_path.parent}.')
        self.profile_saved.emit(profile)

        if was_editing:
            self.cancel_edit(keep_result=True)

    # ---------- arrastrar y soltar ----------
    @staticmethod
    def _first_supported_url(mime) -> str:
        if not mime.hasUrls():
            return ""
        for url in mime.urls():
            path = url.toLocalFile()
            if path.lower().endswith((".exe", ".lnk")):
                return path
        return ""

    def dragEnterEvent(self, event):
        if self._first_supported_url(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        path = self._first_supported_url(event.mimeData())
        if not path:
            event.ignore()
            return
        self._apply_target(path)
        self.name_edit.setFocus()
        self.name_edit.selectAll()
        event.acceptProposedAction()
