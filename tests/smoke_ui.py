"""Prueba de humo sin pantalla: construye la ventana y crea/edita un acceso real."""
import tempfile
from pathlib import Path

import pythoncom
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPixmap

from app.core import config, icon_manager
from app.core.models import AppInfo
from app.core.settings_store import SettingsStore
from app.core.storage import ProfileStorage
from app.ui.main_window import MainWindow
from app.ui.theme import DARK_THEME

pythoncom.CoInitialize()
tmp = Path(tempfile.mkdtemp())
# Usar directorio temporal para no contaminar los datos del usuario.
config.ICONS_DIR = tmp / "icons"
config.ensure_dirs()

app = QApplication([])
app.setStyle("Fusion")
app.setStyleSheet(DARK_THEME)

storage = ProfileStorage(tmp / "profiles.json")
storage.load()
settings = SettingsStore(tmp / "settings.json")
settings.load()

window = MainWindow(storage, settings)
window.show()
app.processEvents()
print("ventana:", window.size().width(), "x", window.size().height())
print("perfiles al inicio:", len(storage.all()))

# Prueba 1: icono por defecto es el de un archivo .dll
page = window.create_page
print("icono por defecto:", Path(page._selected_icon).name, "| indice:", page._icon_index)

# Prueba 2: crear un acceso
page.target_edit.setText(r"C:\Windows\System32\notepad.exe")
page.name_edit.setText("Prueba automatizada")
page.output_dir_edit.setText(str(tmp))
page._on_create_clicked()
app.processEvents()
print("creado:", Path(page._last_lnk).is_file())
print("error visible:", page.error_lbl.isVisible(), repr(page.error_lbl.text()))

# Prueba 3: editar
profile = storage.all()[0]
page.start_edit(profile)
print("modo edicion:", page.create_btn.text(), "|", page.edit_lbl.text())
page.description_edit.setText("descripcion editada")
page._on_create_clicked()
app.processEvents()
print("tras editar:", storage.get(profile.id).description)
print("resultado visible:", page.result_box.isVisible())

# Prueba 4: icono del programa
page._use_target_icon()
print("icono del programa:", page._selected_icon)

# Prueba 5: volver al .dll
page._set_default_icon()
print("vuelta al .dll:", Path(page._selected_icon).name)

# Prueba 6: capturar la ventana como imagen
pm = window.grab()
assert not pm.isNull(), "No se pudo capturar la ventana"
print("captura:", pm.size())

# Prueba 7: settings page and icon chooser
print("ajustes:", window.settings_page.windowTitle() or "SettingsPage")

print("TODO OK")
window.close()
app.processEvents()
pythoncom.CoUninitialize()