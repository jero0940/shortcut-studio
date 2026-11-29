"""Pruebas de la lógica sin interfaz (no necesitan abrir Qt)."""
import json
import tempfile
import unittest
from pathlib import Path

from app.core import validation, win_icons
from app.core.models import ShortcutProfile
from app.core.settings_store import SettingsStore
from app.core.storage import ProfileStorage


class ValidationTests(unittest.TestCase):
    def test_name_ok(self):
        self.assertEqual(validation.validate_name("  Mi acceso  "), "Mi acceso")

    def test_name_vacio(self):
        with self.assertRaises(validation.ValidationError):
            validation.validate_name("   ")

    def test_name_caracteres_invalidos(self):
        for bad in ("a:b", "a*b", "a?b", "a/b", "a\\b", "a|b"):
            with self.assertRaises(validation.ValidationError):
                validation.validate_name(bad)

    def test_name_reservado(self):
        with self.assertRaises(validation.ValidationError):
            validation.validate_name("CON")

    def test_name_punto_final(self):
        with self.assertRaises(validation.ValidationError):
            validation.validate_name("acceso.")

    def test_arguments_control(self):
        with self.assertRaises(validation.ValidationError):
            validation.validate_arguments("hola\nmundo")

    def test_description_una_linea(self):
        with self.assertRaises(validation.ValidationError):
            validation.validate_description("linea1\nlinea2")

    def test_icon_vacio(self):
        self.assertEqual(validation.validate_icon("", 0), ("", 0))

    def test_icon_indice(self):
        with tempfile.NamedTemporaryFile(suffix=".ico") as f:
            with self.assertRaises(validation.ValidationError):
                validation.validate_icon(f.name, 1000)


class ModelTests(unittest.TestCase):
    def test_from_dict_ignora_desconocidos(self):
        p = ShortcutProfile.from_dict(
            {"name": "x", "target": "C:\\a.exe", "raro": 1})
        self.assertEqual(p.name, "x")
        self.assertFalse(hasattr(p, "raro"))

    def test_to_dict_ida_y_vuelta(self):
        p = ShortcutProfile(name="x", target="C:\\a.exe")
        self.assertEqual(ShortcutProfile.from_dict(p.to_dict()).id, p.id)


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "profiles.json"
        self.storage = ProfileStorage(self.file)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_update_delete(self):
        p = ShortcutProfile(name="Uno", target="C:\\a.exe")
        self.storage.add(p)
        self.assertEqual(len(self.storage.all()), 1)

        p.description = "cambio"
        self.storage.update(p)
        recargado = ProfileStorage(self.file)
        recargado.load()
        self.assertEqual(recargado.get(p.id).description, "cambio")

        self.storage.delete(p.id)
        self.assertEqual(self.storage.all(), [])

    def test_duplicate(self):
        p = ShortcutProfile(name="Uno", target="C:\\a.exe")
        self.storage.add(p)
        copia = self.storage.duplicate(p.id)
        self.assertNotEqual(copia.id, p.id)
        self.assertIn("(copia)", copia.name)

    def test_export_import(self):
        self.storage.add(ShortcutProfile(name="Uno", target="C:\\a.exe"))
        export = Path(self.tmp.name) / "export.json"
        self.assertEqual(self.storage.export_to(export), 1)

        otro = ProfileStorage(Path(self.tmp.name) / "otros.json")
        added, skipped = otro.import_from(export)
        self.assertEqual((added, skipped), (1, 0))

    def test_import_invalido(self):
        bad = Path(self.tmp.name) / "bad.json"
        bad.write_text("{ no es json", encoding="utf-8")
        with self.assertRaises(validation.ValidationError):
            self.storage.import_from(bad)

    def test_json_corrupto_se_respalda(self):
        self.file.write_text("{ roto", encoding="utf-8")
        self.storage.load()
        self.assertEqual(self.storage.all(), [])
        self.assertTrue(any(self.file.parent.glob("*.corrupt-*.json")))


class SettingsTests(unittest.TestCase):
    def test_valores_por_defecto_y_persistencia(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "settings.json"
            store = SettingsStore(file)
            store.load()
            self.assertEqual(store.get("last_page"), 0)
            store.set("last_output_dir", "C:\\Temp")
            otra = SettingsStore(file)
            otra.load()
            self.assertEqual(otra.get("last_output_dir"), "C:\\Temp")

    def test_json_roto_no_revienta(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "settings.json"
            file.write_text("no json", encoding="utf-8")
            store = SettingsStore(file)
            store.load()
            self.assertEqual(store.get("last_page"), 0)


@unittest.skipUnless(Path("C:\\Windows\\System32\\notepad.exe").is_file(),
                     "requiere Windows con notepad.exe")
class WinIconTests(unittest.TestCase):
    def test_cuenta_y_renderiza(self):
        exe = "C:\\Windows\\System32\\notepad.exe"
        self.assertGreater(win_icons.count_icons(exe), 0)
        img = win_icons.render_icon(exe, 0, 32)
        self.assertIsNotNone(img)
        self.assertEqual(img.size, (32, 32))

    def test_archivo_sin_iconos(self):
        self.assertEqual(win_icons.count_icons("C:\\no\\existe.exe"), 0)


if __name__ == "__main__":
    unittest.main()
