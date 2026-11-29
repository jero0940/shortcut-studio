"""Tarjeta que representa una aplicación detectada o un perfil guardado."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton


class AppCard(QFrame):
    """Tarjeta reutilizable: icono + título + subtítulo + hasta 3 botones de acción."""

    primary_clicked = Signal()
    secondary_clicked = Signal()
    tertiary_clicked = Signal()

    def __init__(self, title: str, subtitle: str = "", icon: QIcon | None = None,
                 primary_label: str = "Usar", secondary_label: str = "",
                 tertiary_label: str = "", danger_secondary: bool = False,
                 parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        root = QHBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(12)

        self.icon_label = QLabel()
        self.icon_label.setObjectName("CardIcon")
        self.icon_label.setFixedSize(40, 40)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if icon is not None and not icon.isNull():
            self.icon_label.setPixmap(icon.pixmap(32, 32))
        root.addWidget(self.icon_label)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-weight: 600;")
        text_col.addWidget(self.title_lbl)
        if subtitle:
            sub_lbl = QLabel(subtitle)
            sub_lbl.setObjectName("Hint")
            sub_lbl.setWordWrap(False)
            sub_lbl.setToolTip(subtitle)
            text_col.addWidget(sub_lbl)
        root.addLayout(text_col, stretch=1)

        if tertiary_label:
            btn3 = QPushButton(tertiary_label)
            btn3.clicked.connect(self.tertiary_clicked.emit)
            root.addWidget(btn3)

        if secondary_label:
            btn2 = QPushButton(secondary_label)
            if danger_secondary:
                btn2.setObjectName("DangerButton")
            btn2.clicked.connect(self.secondary_clicked.emit)
            root.addWidget(btn2)

        if primary_label:
            btn1 = QPushButton(primary_label)
            btn1.clicked.connect(self.primary_clicked.emit)
            root.addWidget(btn1)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.primary_clicked.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
