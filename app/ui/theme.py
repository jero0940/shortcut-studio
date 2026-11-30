"""Hoja de estilos QSS: tema claro en blanco y negro."""

BG = "#ffffff"
PANEL = "#f6f6f6"
PANEL_ALT = "#ececec"
BORDER = "#d5d5d5"
TEXT = "#101010"
TEXT_DIM = "#6a6a6a"
ACCENT = "#111111"
ACCENT_HOVER = "#2e2e2e"
SUCCESS = "#111111"
DANGER = "#111111"

DARK_THEME = f"""
* {{ color: {TEXT}; font-size: 13px; }}
QWidget {{ background-color: {BG}; }}
QLabel {{ background: transparent; }}
QMainWindow, QDialog {{ background-color: {BG}; }}

#Sidebar {{ background-color: {PANEL}; border-right: 1px solid {BORDER}; }}
#SidebarTitle {{ font-size: 16px; font-weight: 700; padding: 18px 16px 8px 16px; }}
#SidebarSubtitle {{ color: {TEXT_DIM}; padding: 0 16px 16px 16px; font-size: 11px; }}

QPushButton#NavButton {{
    text-align: left; padding: 10px 16px; border: none; border-radius: 8px;
    background: transparent; margin: 2px 10px;
}}
QPushButton#NavButton:hover {{ background-color: {PANEL_ALT}; }}
QPushButton#NavButton:checked {{ background-color: {ACCENT}; color: #ffffff; font-weight: 600; }}

QFrame#Card {{
    background-color: {BG}; border: 1px solid {BORDER}; border-radius: 12px;
}}
QFrame#Card:hover {{ border: 1px solid {ACCENT}; }}

QLabel#PageTitle {{ font-size: 20px; font-weight: 700; }}
QLabel#PageSubtitle {{ color: {TEXT_DIM}; font-size: 12px; }}
QLabel#SectionLabel {{ color: {TEXT_DIM}; font-size: 11px; font-weight: 600; letter-spacing: 1px; }}
QLabel#Hint {{ color: {TEXT_DIM}; font-size: 11px; }}
QLabel#ErrorLabel {{ color: #000000; font-weight: 600; font-size: 12px;
                     border: 1px solid #000000; border-radius: 6px; padding: 6px 8px; }}
QLabel#OkLabel {{ color: #000000; font-weight: 600; font-size: 12px; }}
QLabel#CardIcon {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px; }}

QGroupBox {{
    border: 1px solid {BORDER}; border-radius: 10px; margin-top: 14px;
    padding: 14px 12px 10px 12px; background: {BG};
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 14px; padding: 0 6px;
    color: {TEXT_DIM}; font-weight: 600; background: {BG};
}}

QLineEdit, QTextEdit, QComboBox, QSpinBox {{
    background-color: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 8px 10px; selection-background-color: {ACCENT}; selection-color: #ffffff;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 1px solid {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {BG}; border: 1px solid {BORDER}; selection-background-color: {ACCENT};
    selection-color: #ffffff; outline: none;
}}

QLineEdit#SearchBox {{
    background: {PANEL}; border: 1px solid {BORDER}; border-radius: 16px;
    padding: 9px 14px; font-size: 13px;
}}

QPushButton {{
    background-color: {BG}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 9px 16px;
}}
QPushButton:hover {{ border-color: {ACCENT}; background-color: {PANEL}; }}
QPushButton:pressed {{ background-color: {PANEL_ALT}; }}
QPushButton:disabled {{ color: {TEXT_DIM}; border-color: {PANEL_ALT}; }}

QPushButton#PrimaryButton {{
    background-color: {ACCENT}; color: #ffffff; font-weight: 600; border: none;
}}
QPushButton#PrimaryButton:hover {{ background-color: {ACCENT_HOVER}; }}
QPushButton#PrimaryButton:disabled {{ background-color: #b9b9b9; color: #ffffff; }}
QPushButton#DangerButton {{ border: 1px solid {ACCENT}; color: {ACCENT}; background: transparent; }}
QPushButton#DangerButton:hover {{ background-color: {ACCENT}; color: #ffffff; }}

QPushButton#IconChoice {{
    background: {BG}; border: 1px solid {BORDER}; border-radius: 8px; padding: 4px;
}}
QPushButton#IconChoice:hover {{ border-color: {ACCENT}; background: {PANEL}; }}
QPushButton#IconChoice:checked {{ border: 2px solid {ACCENT}; background: {PANEL_ALT}; }}

QListWidget, QTableWidget {{
    background-color: {BG}; border: 1px solid {BORDER}; border-radius: 10px;
    outline: none;
}}
QListWidget::item, QTableWidget::item {{ padding: 6px; border: none; }}
QListWidget::item:selected, QTableWidget::item:selected {{
    background-color: {ACCENT}; color: #ffffff;
}}
QListWidget::item:hover {{ background-color: {PANEL_ALT}; }}
QListWidget::item:selected:hover {{ background-color: {ACCENT_HOVER}; }}
QHeaderView::section {{
    background-color: {PANEL}; border: none; border-bottom: 1px solid {BORDER};
    padding: 8px; color: {TEXT_DIM}; font-weight: 600;
}}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #c9c9c9; border-radius: 5px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #c9c9c9; border-radius: 5px; min-width: 24px; }}
QScrollBar::handle:horizontal:hover {{ background: {ACCENT}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QMenu {{ background: {BG}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 7px 24px 7px 14px; border-radius: 6px; }}
QMenu::item:selected {{ background: {ACCENT}; color: #ffffff; }}

QCheckBox::indicator {{
    width: 16px; height: 16px; border: 1px solid {BORDER}; border-radius: 4px;
    background: {BG};
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}

QToolTip {{
    background-color: {ACCENT}; color: #ffffff; border: none;
    padding: 4px 8px; border-radius: 6px;
}}

#Toast {{ border-radius: 10px; }}
#ToastSuccess {{ background-color: {ACCENT}; }}
#ToastError {{ background-color: {BG}; border: 2px solid {ACCENT}; }}
#ToastSuccess QLabel {{ color: #ffffff; font-weight: 600; }}
#ToastError QLabel {{ color: {TEXT}; font-weight: 600; }}
"""
