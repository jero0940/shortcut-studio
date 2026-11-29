"""Página: lista de perfiles guardados, con editar/abrir/duplicar/eliminar/exportar/importar."""
import logging
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QMessageBox, QScrollArea, QLineEdit, QFrame, QMenu,
)

from app.core.shortcut_manager import (
    create_shortcut, delete_shortcut, open_shortcut, reveal_in_explorer,
    unique_lnk_path,
)
from app.core.validation import ValidationError
from app.ui.widgets.app_card import AppCard
from app.ui.widgets.icons import profile_icon

log = logging.getLogger(__name__)


class ProfilesPage(QWidget):
    notify_success = Signal(str)
    notify_error = Signal(str)
    edit_requested = Signal(str)   # id del perfil

    def __init__(self, storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self._cards: list[tuple[AppCard, str]] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(12)

        title = QLabel("Mis perfiles")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Accesos directos que has creado con Shortcut Studio.")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setObjectName("SearchBox")
        self.search.setPlaceholderText("Buscar perfil…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        toolbar.addWidget(self.search, stretch=1)

        export_btn = QPushButton("Exportar…")
        export_btn.clicked.connect(self._export)
        import_btn = QPushButton("Importar…")
        import_btn.clicked.connect(self._import)
        toolbar.addWidget(export_btn)
        toolbar.addWidget(import_btn)
        root.addLayout(toolbar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 6, 0)
        self.content_layout.setSpacing(8)
        self.empty_lbl = QLabel("Todavía no has creado ningún acceso directo.")
        self.empty_lbl.setObjectName("Hint")
        self.content_layout.addWidget(self.empty_lbl)
        self.content_layout.addStretch(1)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, stretch=1)

    # ---------- lista ----------
    def refresh(self):
        for card, _ in self._cards:
            card.deleteLater()
        self._cards.clear()
        while self.content_layout.count() > 2:
            item = self.content_layout.takeAt(1)
            if item.widget() and item.widget() is not self.empty_lbl:
                item.widget().deleteLater()

        profiles = self.storage.all()
        for p in profiles:
            exists = bool(p.lnk_path) and Path(p.lnk_path).is_file()
            if exists:
                subtitle = f"{p.target}  ·  {Path(p.lnk_path).name}"
            elif p.lnk_path:
                subtitle = f"{p.target}  ·  archivo no encontrado"
            else:
                subtitle = f"{p.target}  ·  sin archivo"
            card = AppCard(
                p.name, subtitle,
                icon=profile_icon(p.icon_path, p.icon_index, p.target),
                primary_label="Editar",
                secondary_label="Eliminar",
                tertiary_label="Abrir" if exists else "",
                danger_secondary=True,
            )
            card.primary_clicked.connect(lambda pid=p.id: self._edit(pid))
            card.secondary_clicked.connect(lambda pid=p.id: self._delete(pid))
            if exists:
                card.tertiary_clicked.connect(lambda pid=p.id: self._open(pid))
            card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            card.customContextMenuRequested.connect(
                lambda pos, pid=p.id, c=card: self._context_menu(c, pos, pid))
            hay = f"{p.name} {p.target} {Path(p.lnk_path).name if p.lnk_path else ''}".casefold()
            self._cards.append((card, hay))
            self.content_layout.insertWidget(self.content_layout.count() - 1, card)

        self.empty_lbl.setText(
            "Todavía no has creado ningún acceso directo." if not profiles
            else "Ningún perfil coincide con la búsqueda.")
        self._filter(self.search.text())

    def _filter(self, text: str):
        needle = (text or "").strip().casefold()
        visible = 0
        for card, hay in self._cards:
            match = not needle or needle in hay
            card.setVisible(match)
            visible += 1 if match else 0
        self.empty_lbl.setVisible(visible == 0)

    # ---------- acciones ----------
    def _context_menu(self, card: AppCard, pos, profile_id: str):
        p = self.storage.get(profile_id)
        if not p:
            return
        exists = bool(p.lnk_path) and Path(p.lnk_path).is_file()
        menu = QMenu(self)
        act_edit = menu.addAction("Editar")
        act_open = menu.addAction("Abrir acceso")
        act_open.setEnabled(exists)
        act_folder = menu.addAction("Abrir carpeta")
        act_folder.setEnabled(exists)
        menu.addSeparator()
        act_dup = menu.addAction("Duplicar")
        act_del = menu.addAction("Eliminar")
        chosen = menu.exec(card.mapToGlobal(pos))
        if chosen is act_edit:
            self._edit(profile_id)
        elif chosen is act_open:
            self._open(profile_id)
        elif chosen is act_folder:
            try:
                reveal_in_explorer(p.lnk_path)
            except (ValidationError, OSError) as e:
                self.notify_error.emit(str(e))
        elif chosen is act_dup:
            self._duplicate(profile_id)
        elif chosen is act_del:
            self._delete(profile_id)

    def _edit(self, profile_id: str):
        self.edit_requested.emit(profile_id)

    def _open(self, profile_id: str):
        p = self.storage.get(profile_id)
        if not p:
            return
        try:
            open_shortcut(p.lnk_path)
        except (ValidationError, OSError) as e:
            self.notify_error.emit(str(e))
            self.refresh()

    def _duplicate(self, profile_id: str):
        src = self.storage.get(profile_id)
        if not src:
            return
        try:
            new = self.storage.duplicate(profile_id)
            out_dir = Path(src.lnk_path).parent if src.lnk_path else Path.home()
            lnk_path = unique_lnk_path(out_dir, new.name)
            create_shortcut(new, lnk_path)
            new.lnk_path = str(lnk_path)
            self.storage.update(new)
            self.refresh()
            self.notify_success.emit(f'Perfil duplicado como "{new.name}".')
        except (ValidationError, OSError) as e:
            self.notify_error.emit(f"No se pudo duplicar: {e}")

    def _delete(self, profile_id: str):
        p = self.storage.get(profile_id)
        if not p:
            return
        reply = QMessageBox.question(
            self, "Eliminar acceso",
            f'¿Eliminar el perfil "{p.name}" y su archivo .lnk? '
            "Esta acción no se puede deshacer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            if p.lnk_path:
                delete_shortcut(p.lnk_path)
        except OSError as e:
            log.warning("No se pudo borrar el archivo .lnk: %s", e)
        self.storage.delete(profile_id)
        self.refresh()
        self.notify_success.emit(f'Perfil "{p.name}" eliminado.')

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar configuración", "shortcut-studio-export.json",
            "JSON (*.json)")
        if not path:
            return
        try:
            count = self.storage.export_to(path)
            self.notify_success.emit(f"{count} perfil(es) exportado(s).")
        except OSError as e:
            self.notify_error.emit(f"No se pudo exportar: {e}")

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Importar configuración", "", "JSON (*.json)")
        if not path:
            return
        try:
            added, skipped = self.storage.import_from(path)
            self.refresh()
            msg = f"{added} perfil(es) importado(s)."
            if skipped:
                msg += f" {skipped} omitido(s) por estar incompletos."
            self.notify_success.emit(msg)
        except ValidationError as e:
            self.notify_error.emit(str(e))
