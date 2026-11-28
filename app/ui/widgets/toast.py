"""Notificación flotante de éxito/error (animación sutil de aparición/desaparición)."""
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QPoint
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout


class Toast(QWidget):
    """Pequeño aviso que aparece en la esquina inferior derecha de la ventana padre."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setWindowFlags(Qt.WindowType.SubWindow)
        self._label = QLabel()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.addWidget(self._label)
        self.hide()
        self._anim = QPropertyAnimation(self, b"pos")
        self._anim.setDuration(220)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._slide_out)

    def _show_message(self, text: str, object_name: str, millis: int) -> None:
        self.setObjectName("Toast")
        self._label.setText(text)
        self.setProperty("class", object_name)
        self.setStyleSheet(self.styleSheet())  # forzar reevaluación del QSS
        self.adjustSize()

        parent = self.parentWidget()
        if parent is None:
            return
        end_x = parent.width() - self.width() - 24
        end_y = parent.height() - self.height() - 24
        start_pos = QPoint(end_x, parent.height())
        end_pos = QPoint(end_x, end_y)

        self.setObjectName(object_name)
        self.move(start_pos)
        self.show()
        self.raise_()

        self._anim.stop()
        self._anim.setStartValue(start_pos)
        self._anim.setEndValue(end_pos)
        self._anim.start()
        self._hide_timer.start(millis)

    def _slide_out(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            self.hide()
            return
        self._anim.stop()
        self._anim.setStartValue(self.pos())
        self._anim.setEndValue(QPoint(self.pos().x(), parent.height()))
        self._anim.finished.connect(self.hide)
        self._anim.start()

    def success(self, text: str, millis: int = 2800) -> None:
        self._show_message(f"✓ {text}", "ToastSuccess", millis)

    def error(self, text: str, millis: int = 3600) -> None:
        self._show_message(f"✗ {text}", "ToastError", millis)
