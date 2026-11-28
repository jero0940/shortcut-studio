"""Ventana principal: menú lateral + panel apilado de páginas."""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QButtonGroup,
)

from app.core import config
from app.ui.pages.create_page import CreatePage
from app.ui.pages.profiles_page import ProfilesPage
from app.ui.pages.settings_page import SettingsPage
from app.ui.widgets.toast import Toast


class MainWindow(QMainWindow):
    def __init__(self, storage):
        super().__init__()
        self.storage = storage
        self.setWindowTitle(config.APP_NAME)
        self.resize(1080, 680)
        self.setMinimumSize(860, 560)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        root.addWidget(self._build_sidebar())

        self.stack = QStackedWidget()
        self.create_page = CreatePage(self.storage)
        self.profiles_page = ProfilesPage(self.storage)
        self.settings_page = SettingsPage()
        for page in (self.create_page, self.profiles_page, self.settings_page):
            self.stack.addWidget(page)
        root.addWidget(self.stack, stretch=1)

        self.toast = Toast(central)

        self.create_page.notify_success.connect(self.toast.success)
        self.create_page.notify_error.connect(self.toast.error)
        self.create_page.profile_created.connect(lambda _p: self.profiles_page.refresh())
        self.profiles_page.notify_success.connect(self.toast.success)
        self.profiles_page.notify_error.connect(self.toast.error)

        self.nav_group.buttons()[0].setChecked(True)
        self.stack.setCurrentIndex(0)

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
            ("＋  Crear acceso", 0),
            ("☰  Mis perfiles", 1),
            ("⚙  Ajustes", 2),
        ]
        for label, index in items:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _checked, i=index: self._navigate(i))
            self.nav_group.addButton(btn, index)
            lay.addWidget(btn)

        lay.addStretch(1)
        version_lbl = QLabel(f"v{config.VERSION}")
        version_lbl.setObjectName("Hint")
        version_lbl.setContentsMargins(16, 0, 0, 0)
        lay.addWidget(version_lbl)
        return sidebar

    def _navigate(self, index: int):
        self.stack.setCurrentIndex(index)
        if index == 1:
            self.profiles_page.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Reposiciona el toast si estuviera visible al redimensionar la ventana.
        if self.toast.isVisible():
            self.toast.move(self.width() - self.toast.width() - 24,
                             self.height() - self.toast.height() - 24)
