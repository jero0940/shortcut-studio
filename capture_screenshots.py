"""Genera capturas reales de Shortcut Studio en assets/.

Uso:
    .venv\\Scripts\\python.exe capture_screenshots.py           # las tres páginas
    .venv\\Scripts\\python.exe capture_screenshots.py create    # solo una

Cada página se captura en un proceso independiente para que el widget se
dibuje una sola vez, ya con su tamaño final: así no quedan restos de pintado
de tamaños anteriores.

Se renderiza con la plataforma gráfica real de Windows (no `offscreen`), así
el texto sale con las fuentes del sistema y nítido. La ventana nunca se
muestra en pantalla: se dibuja con `QWidget.render()`, por eso las capturas
pueden ser más altas que el monitor.

No modifica los perfiles ni los ajustes reales del usuario: usa una carpeta
temporal para ambos.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pythoncom

pythoncom.CoInitialize()

from PySide6.QtCore import QEvent, QPoint
from PySide6.QtGui import QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from app.core import config, icon_manager
from app.core.app_scanner import scan_installed_apps
from app.core.models import AppInfo, ShortcutProfile
from app.core.settings_store import SettingsStore
from app.core.shortcut_manager import create_shortcut
from app.core.storage import ProfileStorage
from app.ui.main_window import MainWindow
from app.ui.theme import DARK_THEME

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"

SISTEMA = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32"

# página -> (índice, alto de la captura)
PAGINAS = {
    "create": (0, 900),
    "profiles": (1, 700),
    "settings": (2, 1000),
}


def capturar(pagina: str) -> None:
    indice, alto = PAGINAS[pagina]
    ancho = 1280

    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(DARK_THEME)

    config.ensure_dirs()
    icon_manager.ensure_builtin_icons(config.ICONS_DIR)

    tmp = Path(tempfile.mkdtemp(prefix="shortcut-studio-capturas-"))

    # Ajustes en una copia temporal: no se toca la geometría ni el camuflaje reales.
    ajustes_tmp = tmp / "settings.json"
    if config.SETTINGS_FILE.is_file():
        shutil.copyfile(config.SETTINGS_FILE, ajustes_tmp)
    settings = SettingsStore(ajustes_tmp)
    settings.load()
    settings.set("window_geometry", "")
    settings.set("last_page", indice)

    # Perfiles de ejemplo con sus .lnk reales dentro de la carpeta temporal.
    storage = ProfileStorage(tmp / "profiles.json")
    destino_lnk = tmp / "accesos"
    destino_lnk.mkdir(exist_ok=True)

    for nombre, exe, descripcion in (
        ("Bloc de notas", "notepad.exe", "Acceso con icono .dll"),
        ("Paint", "mspaint.exe", "Icono tomado del propio programa"),
        ("Símbolo del sistema", "cmd.exe", "Ventana normal, sin argumentos"),
        ("Editor del Registro", "regedit.exe", "Perfil de ejemplo"),
    ):
        perfil = ShortcutProfile(
            name=nombre,
            target=str(SISTEMA / exe),
            description=descripcion,
        )
        try:
            perfil.lnk_path = create_shortcut(perfil, destino_lnk / f"{nombre}.lnk")
        except Exception:
            perfil.lnk_path = ""
        storage.add(perfil)

    window = MainWindow(storage, settings)
    window.create_page.shutdown()

    if pagina == "create":
        # Detección de aplicaciones en primer plano (sin hilo) para que la lista
        # salga llena sin necesitar el bucle de eventos.
        window.create_page._on_scan_done(scan_installed_apps())
        formulario = window.create_page
        formulario._use_app(AppInfo("Bloc de notas", str(SISTEMA / "notepad.exe")))
        formulario.description_edit.setText("Acceso con icono .dll")
        formulario.output_dir_edit.setText(str(Path.home() / "Desktop"))
        for campo in (formulario.target_edit, formulario.description_edit,
                      formulario.output_dir_edit):
            campo.setCursorPosition(0)

    window.nav_group.button(indice).setChecked(True)
    window.stack.setCurrentIndex(indice)
    if pagina == "profiles":
        window.profiles_page.refresh()

    # Tamaño final antes de cualquier dibujado.
    window.resize(ancho, alto)
    window.ensurePolished()
    central = window.centralWidget()
    central.resize(ancho, alto)
    if central.layout():
        central.layout().activate()
    actual = window.stack.currentWidget()
    actual.setGeometry(window.stack.rect())
    if actual.layout():
        actual.layout().activate()
    for _ in range(4):
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()

    if pagina == "create":
        # Al renderizar una ventana oculta, las tarjetas que quedan por debajo
        # del área visible se dibujan fuera de la lista. Ocultarlas evita ese
        # resto; el contenido visible no cambia.
        alto_visible = window.create_page.scroll.viewport().height()
        for tarjeta, _ in window.create_page._cards:
            if tarjeta.y() >= alto_visible:
                tarjeta.hide()

    pixmap = QPixmap(ancho, alto)
    pixmap.fill()
    painter = QPainter(pixmap)
    window.render(painter, QPoint(0, 0))
    painter.end()

    destino = ASSETS / f"screenshot_{pagina}.png"
    pixmap.save(str(destino))
    print(f"{pagina}: {destino} ({pixmap.width()}x{pixmap.height()})", flush=True)


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    if len(sys.argv) > 1:
        capturar(sys.argv[1])
        sys.stdout.flush()
        # Salida inmediata: evita el fallo de cierre de pywin32/Qt.
        os._exit(0)

    for pagina in PAGINAS:
        # Sin check: en Windows el proceso hijo puede terminar con un código
        # anómalo al cerrar pywin32/Qt después de guardar la captura.
        subprocess.run([sys.executable, str(Path(__file__).resolve()), pagina],
                       check=False)


if __name__ == "__main__":
    main()
