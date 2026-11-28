"""Hoja de estilos QSS: tema oscuro de la aplicación."""

BG = "#1c1f27"
PANEL = "#242834"
PANEL_ALT = "#2b3244"
BORDER = "#3a4152"
TEXT = "#e6e9ef"
TEXT_DIM = "#9aa2b2"
ACCENT = "#6ea8fe"
ACCENT_HOVER = "#8bb8ff"
SUCCESS = "#57c7a3"
DANGER = "#e2707a"

DARK_THEME = f"""
* {{ color: {TEXT}; font-size: 13px; }}
QWidget {{ background-color: {BG}; }}
QMainWindow {{ background-color: {BG}; }}

#Sidebar {{ background-color: {PANEL}; border-right: 1px solid {BORDER}; }}
#SidebarTitle {{ font-size: 16px; font-weight: 600; padding: 18px 16px 8px 16px; }}
#SidebarSubtitle {{ color: {TEXT_DIM}; padding: 0 16px 16px 16px; font-size: 11px; }}

QPushButton#NavButton {{
    text-align: left; padding: 10px 16px; border: none; border-radius: 8px;
    background: transparent; margin: 2px 10px;
}}
QPushButton#NavButton:hover {{ background-color: {PANEL_ALT}; }}
QPushButton#NavButton:checked {{ background-color: {ACCENT}; color: #14161c; font-weight: 600; }}

QFrame#Card {{
    background-color: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px;
}}
QFrame#Card:hover {{ border: 1px solid {ACCENT}; }}

QLabel#PageTitle {{ font-size: 20px; font-weight: 700; }}
QLabel#PageSubtitle {{ color: {TEXT_DIM}; font-size: 12px; }}
QLabel#SectionLabel {{ color: {TEXT_DIM}; font-size: 11px; font-weight: 600; letter-spacing: 1px; }}
QLabel#Hint {{ color: {TEXT_DIM}; font-size: 11px; }}

QLineEdit, QTextEdit, QComboBox, QSpinBox {{
    background-color: {PANEL_ALT}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 8px 10px; selection-background-color: {ACCENT};
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{ border: 1px solid {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}

QPushButton {{
    background-color: {PANEL_ALT}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 9px 16px;
}}
QPushButton:hover {{ background-color: {BORDER}; }}
QPushButton:disabled {{ color: {TEXT_DIM}; }}

QPushButton#PrimaryButton {{
    background-color: {ACCENT}; color: #14161c; font-weight: 600; border: none;
}}
QPushButton#PrimaryButton:hover {{ background-color: {ACCENT_HOVER}; }}
QPushButton#DangerButton {{ border: 1px solid {DANGER}; color: {DANGER}; background: transparent; }}
QPushButton#DangerButton:hover {{ background-color: rgba(226,112,122,40); }}

QListWidget, QTableWidget {{
    background-color: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px;
    outline: none;
}}
QListWidget::item, QTableWidget::item {{ padding: 6px; border: none; }}
QListWidget::item:selected, QTableWidget::item:selected {{
    background-color: {PANEL_ALT}; border-left: 3px solid {ACCENT};
}}
QHeaderView::section {{
    background-color: {PANEL}; border: none; border-bottom: 1px solid {BORDER};
    padding: 8px; color: {TEXT_DIM}; font-weight: 600;
}}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 5px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

QToolTip {{
    background-color: {PANEL_ALT}; color: {TEXT}; border: 1px solid {BORDER};
    padding: 4px 8px; border-radius: 6px;
}}

#Toast {{ border-radius: 10px; }}
#ToastSuccess {{ background-color: {SUCCESS}; }}
#ToastError {{ background-color: {DANGER}; }}
#ToastSuccess QLabel, #ToastError QLabel {{ color: #14161c; font-weight: 600; }}
"""
