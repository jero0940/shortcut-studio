"""Tarjeta que representa una aplicación detectada o un perfil guardado."""
from PySide6.QtCore import Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton


class AppCard(QFrame):
    """Tarjeta reutilizable: icono + título + subtítulo + hasta 2 botones de acción."""

    primary_clicked = Signal()
    secondary_clicked = Signal()

    def __init__(self, title: str, subtitle: str = "", icon: QIcon | None = None,
                 primary_label: str = "Usar", secondary_label: str = "",
                 parent=None):
        super().__init__(parent)
        self.setObjectName("Card")

        root = QHBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(12)

        icon_label = QLabel()
        icon_label.setFixedSize(40, 40)
        if icon is not None and not icon.isNull():
            icon_label.setPixmap(icon.pixmap(40, 40))
        root.addWidget(icon_label)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-weight: 600;")
        text_col.addWidget(title_lbl)
        if subtitle:
            sub_lbl = QLabel(subtitle)
            sub_lbl.setObjectName("Hint")
            sub_lbl.setWordWrap(False)
            text_col.addWidget(sub_lbl)
        root.addLayout(text_col, stretch=1)

        if secondary_label:
            btn2 = QPushButton(secondary_label)
            btn2.clicked.connect(self.secondary_clicked.emit)
            root.addWidget(btn2)

        if primary_label:
            btn1 = QPushButton(primary_label)
            btn1.clicked.connect(self.primary_clicked.emit)
            root.addWidget(btn1)
