"""Ventana principal: menú lateral + panel apilado de páginas."""
import logging

from PySide6.QtCore import QByteArray
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QButtonGroup, QApplication,
)

from app.core import config
from app.ui.pages.create_page import CreatePage
from app.ui.pages.profiles_page import ProfilesPage
from app.ui.pages.settings_page import SettingsPage
from app.ui.widgets.icons import settings_icon
from app.ui.widgets.toast import Toast

log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, storage, settings):
        super().__init__()
        self.storage = storage
        self.settings = settings
        self.setWindowTitle(f"{config.APP_NAME} — v{config.VERSION}")
        self.resize(1240, 780)
        self.setMinimumSize(1000, 640)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        root.addWidget(self._build_sidebar())

        self.stack = QStackedWidget()
        self.create_page = CreatePage(self.storage, self.settings)
        self.profiles_page = ProfilesPage(self.storage)
        self.settings_page = SettingsPage(
            self.settings, lambda: self.create_page.apps)
        for page in (self.create_page, self.profiles_page, self.settings_page):
            self.stack.addWidget(page)
        root.addWidget(self.stack, stretch=1)

        self.toast = Toast(central)

        self.create_page.notify_success.connect(self.toast.success)
        self.create_page.notify_error.connect(self.toast.error)
        self.create_page.profile_saved.connect(self._on_profile_saved)
        self.profiles_page.notify_success.connect(self.toast.success)
        self.profiles_page.notify_error.connect(self.toast.error)
        self.profiles_page.edit_requested.connect(self._edit_profile)
        self.settings_page.icons_changed.connect(self._on_icons_changed)
        self.settings_page.camouflage_changed.connect(self._on_camouflage_changed)

        self._restore_geometry()
        self._install_shortcuts()

        page = self.settings.get("last_page", 0)
        if not isinstance(page, int) or not 0 <= page < self.stack.count():
            page = 0
        self.nav_group.button(page).setChecked(True)
        self.stack.setCurrentIndex(page)

    # ---------- barra lateral ----------
    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        lay = QVBoxLayout(sidebar)
        lay.setContentsMargins(0, 0, 0, 12)
        lay.setSpacing(0)

        title = QLabel(config.APP_NAME)
        title.setObjectName("SidebarTitle")
        subtitle = QLabel("Organiza tus accesos directos")
        subtitle.setObjectName("SidebarSubtitle")
        lay.addWidget(title)
        lay.addWidget(subtitle)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        items = [
            ("＋  Crear acceso", 0, "Ctrl+1"),
            ("☰  Mis perfiles", 1, "Ctrl+2"),
            ("⚙  Ajustes", 2, "Ctrl+3"),
        ]
        for label, index, keys in items:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.setToolTip(keys)
            btn.clicked.connect(lambda _checked, i=index: self._navigate(i))
            self.nav_group.addButton(btn, index)
            lay.addWidget(btn)

        lay.addStretch(1)
        version_lbl = QLabel(f"v{config.VERSION}")
        version_lbl.setObjectName("Hint")
        version_lbl.setContentsMargins(16, 0, 0, 0)
        lay.addWidget(version_lbl)
        return sidebar

    def _install_shortcuts(self):
        for keys, index in (("Ctrl+1", 0), ("Ctrl+2", 1), ("Ctrl+3", 2)):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.activated.connect(
                lambda i=index: (self.nav_group.button(i).setChecked(True),
                                 self._navigate(i)))

    def _navigate(self, index: int):
        self.stack.setCurrentIndex(index)
        if index == 1:
            self.profiles_page.refresh()
        self.settings.set("last_page", index)

    def _edit_profile(self, profile_id: str):
        profile = self.storage.get(profile_id)
        if not profile:
            return
        self.nav_group.button(0).setChecked(True)
        self.stack.setCurrentIndex(0)
        self.settings.set("last_page", 0)
        self.create_page.start_edit(profile)

    def _on_profile_saved(self, _profile):
        self.profiles_page.refresh()

    def _on_icons_changed(self):
        icon = settings_icon(self.settings, "app", 64)
        if not icon.isNull():
            self.setWindowIcon(icon)
            app = QApplication.instance()
            if app is not None:
                app.setWindowIcon(icon)
        self.create_page.refresh_default_icon()
        self.profiles_page.refresh()

    def _on_camouflage_changed(self):
        """Pregunta al usuario si quiere reiniciar para aplicar el camuflaje."""
        from PySide6.QtWidgets import QMessageBox
        name = self.settings.get("camouflage_name", "")
        if not name:
            return
        reply = QMessageBox.question(
            self, "Camuflaje",
            f"Para aplicar el camuflaje como «{name}» es necesario reiniciar "
            f"la aplicación.\n\n¿Quieres reiniciar ahora? La app se copiará con "
            f"ese nombre y se relanzará automáticamente.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._restart_camouflaged()

    def _restart_camouflaged(self):
        """Escribe los ajustes y relanza la app para aplicar el camuflaje."""
        from app.core.camouflage import apply_camouflage, is_camouflaged
        name = self.settings.get("camouflage_name", "")
        if not name or is_camouflaged(name):
            return
        self.settings._save()
        if apply_camouflage(name):
            self.close()

    # ---------- geometría ----------
    def _restore_geometry(self):
        raw = self.settings.get("window_geometry")
        if not raw:
            return
        try:
            self.restoreGeometry(QByteArray.fromBase64(raw.encode("ascii")))
        except (ValueError, AttributeError):
            log.warning("Geometría guardada no válida", exc_info=True)

    def closeEvent(self, event):
        self.create_page.shutdown()
        try:
            geo = bytes(self.saveGeometry().toBase64()).decode("ascii")
            self.settings.set("window_geometry", geo)
        except Exception:  # noqa: BLE001 - nunca impedir el cierre por esto
            log.warning("No se pudo guardar la geometría", exc_info=True)
        super().closeEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Reposiciona el toast si estuviera visible al redimensionar la ventana.
        if self.toast.isVisible():
            self.toast.move(self.width() - self.toast.width() - 24,
                            self.height() - self.toast.height() - 24)
