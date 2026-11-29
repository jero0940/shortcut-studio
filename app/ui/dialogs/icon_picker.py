"""Diálogo para elegir cualquier icono: de una app, de un .exe/.dll (por índice),
de un .ico o de una imagen que se convierte."""
import logging
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFontMetrics, QIcon
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPushButton, QSpinBox, QFileDialog, QDialogButtonBox,
    QScrollArea, QWidget, QGridLayout, QButtonGroup, QApplication,
)

from app.core import config, icon_manager, win_icons
from app.core.models import AppInfo
from app.ui.widgets.icons import file_icon, icon_at

log = logging.getLogger(__name__)
MAX_GRID = 120
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


class IconPickerDialog(QDialog):
    """Devuelve `result_path` (archivo) y `result_index` (posición del icono)."""

    def __init__(self, apps: list[AppInfo], current_path: str = "",
                 current_index: int = 0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Elegir icono")
        self.resize(880, 580)
        self.setMinimumSize(720, 480)

        self._apps = apps
        self.result_path = current_path
        self.result_index = int(current_index)
        self._source = ""
        self._grid_buttons: dict[int, QPushButton] = {}

        self._build_ui()
        self._fill_apps()
        if current_path:
            self._load_source(current_path, current_index)

    # ---------- construcción ----------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        title = QLabel("Elegir icono")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Cualquier icono de cualquier programa, incluidos los de un .dll.")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, stretch=1)

        # ---- izquierda: aplicaciones ----
        left = QVBoxLayout()
        left.setSpacing(8)
        self.search = QLineEdit()
        self.search.setObjectName("SearchBox")
        self.search.setPlaceholderText("Buscar aplicación…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter_apps)
        left.addWidget(self.search)

        self.app_list = QListWidget()
        self.app_list.setIconSize(QSize(24, 24))
        self.app_list.setAlternatingRowColors(False)
        self.app_list.currentItemChanged.connect(self._on_app_changed)
        left.addWidget(self.app_list, stretch=1)
        body.addLayout(left, stretch=3)

        # ---- derecha: origen, índice y rejilla ----
        right = QVBoxLayout()
        right.setSpacing(8)

        preview_row = QHBoxLayout()
        self.preview = QLabel()
        self.preview.setObjectName("CardIcon")
        self.preview.setFixedSize(96, 96)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_row.addWidget(self.preview)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        self.source_lbl = QLabel("Ningún archivo seleccionado")
        self.source_lbl.setObjectName("Hint")
        self.source_lbl.setMinimumWidth(220)
        info_col.addWidget(self.source_lbl)

        idx_row = QHBoxLayout()
        idx_row.addWidget(QLabel("Índice:"))
        self.index_spin = QSpinBox()
        self.index_spin.setRange(0, 0)
        self.index_spin.valueChanged.connect(self._on_index_changed)
        idx_row.addWidget(self.index_spin)
        self.browse_btn = QPushButton("Examinar .exe/.dll/.ico…")
        self.browse_btn.clicked.connect(self._browse)
        idx_row.addWidget(self.browse_btn)
        idx_row.addStretch(1)
        info_col.addLayout(idx_row)

        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("Hint")
        info_col.addWidget(self.count_lbl)
        preview_row.addLayout(info_col, stretch=1)
        right.addLayout(preview_row)

        self.grid_scroll = QScrollArea()
        self.grid_scroll.setWidgetResizable(True)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(6)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.grid_scroll.setWidget(self.grid_host)
        right.addWidget(self.grid_scroll, stretch=1)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.group.idClicked.connect(self._on_grid_clicked)

        body.addLayout(right, stretch=5)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        self.ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.ok_btn.setText("Usar este icono")
        self.ok_btn.setObjectName("PrimaryButton")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        root.addWidget(buttons)

    # ---------- lista de aplicaciones ----------
    def _fill_apps(self):
        for app in self._apps:
            item = QListWidgetItem(file_icon(app.path, 24), app.name)
            item.setToolTip(app.path)
            item.setData(Qt.ItemDataRole.UserRole, app.path)
            self.app_list.addItem(item)
        if not self._apps:
            hint = QListWidgetItem("No hay aplicaciones detectadas: usa «Examinar…».")
            hint.setFlags(Qt.ItemFlag.NoItemFlags)
            self.app_list.addItem(hint)

    def _filter_apps(self, text: str):
        needle = text.strip().casefold()
        for i in range(self.app_list.count()):
            item = self.app_list.item(i)
            if not (item.flags() & Qt.ItemFlag.ItemIsEnabled):
                continue
            hay = (item.text() + " " + (item.data(Qt.ItemDataRole.UserRole) or "")).casefold()
            item.setHidden(bool(needle) and needle not in hay)

    def _on_app_changed(self, current, _previous):
        if current is None:
            return
        path = current.data(Qt.ItemDataRole.UserRole)
        if path:
            self._load_source(path, 0)

    # ---------- origen de iconos ----------
    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecciona un archivo con iconos", "",
            "Iconos y programas (*.ico *.exe *.dll *.png *.jpg *.jpeg *.bmp);;Todos (*.*)")
        if not path:
            return
        p = Path(path)
        if p.suffix.lower() in IMAGE_EXTS:
            dest = config.ICONS_DIR / f"personalizado-{p.stem[:40]}.ico"
            n = 2
            while dest.exists():
                dest = config.ICONS_DIR / f"personalizado-{p.stem[:40]}-{n}.ico"
                n += 1
            try:
                icon_manager.convert_image_to_ico(p, dest)
            except Exception as e:  # noqa: BLE001
                log.exception("No se pudo convertir la imagen")
                self.count_lbl.setText(f"No se pudo convertir la imagen: {e}")
                return
            self._load_source(str(dest), 0)
            return
        self._load_source(path, 0)

    def _load_source(self, path: str, index: int):
        self._source = path
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            total = win_icons.count_icons(path)
        finally:
            QApplication.restoreOverrideCursor()

        self._clear_grid()
        self.source_lbl.setText(self._elide(path))
        self.source_lbl.setToolTip(path)
        if total <= 0:
            self.count_lbl.setText("Este archivo no contiene iconos legibles.")
            self.index_spin.setRange(0, 0)
            self._set_preview(path, 0)
            return

        shown = min(total, MAX_GRID)
        self.index_spin.blockSignals(True)
        self.index_spin.setRange(0, total - 1)
        self.index_spin.setValue(max(0, min(index, total - 1)))
        self.index_spin.blockSignals(False)
        self.count_lbl.setText(
            f"{total} icono(s)" + (f" · mostrando {shown}" if total > shown else ""))

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for i in range(shown):
                btn = QPushButton()
                btn.setObjectName("IconChoice")
                btn.setCheckable(True)
                btn.setFixedSize(40, 40)
                btn.setIcon(icon_at(path, i, 28))
                btn.setIconSize(QSize(28, 28))
                btn.setToolTip(f"Icono {i}")
                self.group.addButton(btn, i)
                self.grid.addWidget(btn, i // 10, i % 10)
                self._grid_buttons[i] = btn
        finally:
            QApplication.restoreOverrideCursor()

        chosen = self.index_spin.value()
        if chosen in self._grid_buttons:
            self._grid_buttons[chosen].setChecked(True)
        self._set_preview(path, chosen)

    def _clear_grid(self):
        for btn in self._grid_buttons.values():
            self.group.removeButton(btn)
            btn.deleteLater()
        self._grid_buttons.clear()
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() and item.widget() not in self._grid_buttons.values():
                item.widget().deleteLater()

    def _on_grid_clicked(self, index: int):
        self.index_spin.setValue(index)

    def _on_index_changed(self, value: int):
        if value in self._grid_buttons:
            self._grid_buttons[value].setChecked(True)
        self._set_preview(self._source, value)

    def _set_preview(self, path: str, index: int):
        icon: QIcon = icon_at(path, index, 96) if path else QIcon()
        self.preview.setPixmap(icon.pixmap(96, 96) if not icon.isNull() else QIcon().pixmap(1, 1))

    @staticmethod
    def _elide(path: str) -> str:
        metrics = QFontMetrics(QLabel().font())
        return metrics.elidedText(path, Qt.TextElideMode.ElideMiddle, 320)

    # ---------- aceptar ----------
    def _accept(self):
        if not self._source:
            self.count_lbl.setText("Selecciona una aplicación o un archivo primero.")
            return
        self.result_path = self._source
        self.result_index = self.index_spin.value()
        self.accept()
