"""Página: lista de perfiles guardados, con editar/duplicar/eliminar/exportar/importar."""
import logging
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QMessageBox, QScrollArea,
)

from app.core.shortcut_manager import create_shortcut, delete_shortcut, unique_lnk_path
from app.core.validation import ValidationError
from app.ui.widgets.app_card import AppCard

log = logging.getLogger(__name__)


class ProfilesPage(QWidget):
    notify_success = Signal(str)
    notify_error = Signal(str)

    def __init__(self, storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Mis perfiles")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Accesos directos que has creado con Shortcut Studio.")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        toolbar = QHBoxLayout()
        toolbar.addStretch(1)
        export_btn = QPushButton("Exportar configuración…")
        export_btn.clicked.connect(self._export)
        import_btn = QPushButton("Importar configuración…")
        import_btn.clicked.connect(self._import)
        toolbar.addWidget(export_btn)
        toolbar.addWidget(import_btn)
        root.addLayout(toolbar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setSpacing(8)
        self.content_layout.addStretch(1)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, stretch=1)

    def refresh(self):
        while self.content_layout.count() > 1:
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        profiles = self.storage.all()
        if not profiles:
            empty = QLabel("Todavía no has creado ningún acceso directo.")
            empty.setObjectName("Hint")
            self.content_layout.insertWidget(0, empty)
            return

        for p in profiles:
            subtitle = f"{p.target}  ·  {Path(p.lnk_path).name if p.lnk_path else 'sin archivo'}"
            card = AppCard(p.name, subtitle, primary_label="Duplicar",
                            secondary_label="Eliminar")
            card.primary_clicked.connect(lambda pid=p.id: self._duplicate(pid))
            card.secondary_clicked.connect(lambda pid=p.id: self._delete(pid))
            self.content_layout.insertWidget(self.content_layout.count() - 1, card)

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
            f'¿Eliminar el perfil "{p.name}" y su archivo .lnk? Esta acción no se puede deshacer.',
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
            self, "Exportar configuración", "shortcut-studio-export.json", "JSON (*.json)")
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
