"""Validación estricta de entradas. Lanza ValidationError con mensaje legible."""
from pathlib import Path

TARGET_EXTS = {".exe", ".lnk"}
ICON_EXTS = {".ico", ".exe", ".dll"}
INVALID_NAME_CHARS = '\\/:*?"<>|'
RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL",
                   *(f"COM{i}" for i in range(1, 10)),
                   *(f"LPT{i}" for i in range(1, 10))}


class ValidationError(ValueError):
    pass


def validate_target(path: str) -> str:
    if not path or not path.strip():
        raise ValidationError("Selecciona el programa de destino.")
    p = Path(path.strip())
    if not p.is_file():
        raise ValidationError(f"La ruta del programa no existe:\n{p}")
    if p.suffix.lower() not in TARGET_EXTS:
        raise ValidationError("Solo se admiten ejecutables (.exe) o accesos (.lnk).")
    return str(p)


def validate_name(name: str) -> str:
    name = (name or "").strip()
    if not name:
        raise ValidationError("El nombre del acceso no puede estar vacío.")
    if len(name) > 100:
        raise ValidationError("El nombre no puede superar 100 caracteres.")
    if any(c in INVALID_NAME_CHARS or ord(c) < 32 for c in name):
        raise ValidationError('El nombre contiene caracteres no permitidos: \\ / : * ? " < > |')
    if name != name.rstrip(". "):
        raise ValidationError("El nombre no puede terminar en punto o espacio.")
    if name.split(".")[0].upper() in RESERVED_NAMES:
        raise ValidationError(f'"{name}" es un nombre reservado de Windows.')
    return name


def validate_arguments(args: str) -> str:
    args = args or ""
    if len(args) > 1000:
        raise ValidationError("Los argumentos no pueden superar 1000 caracteres.")
    if any(ord(c) < 32 for c in args):
        raise ValidationError("Los argumentos no pueden contener saltos de línea ni caracteres de control.")
    return args


def validate_description(desc: str) -> str:
    desc = desc or ""
    if len(desc) > 250:
        raise ValidationError("La descripción no puede superar 250 caracteres.")
    if "\n" in desc or "\r" in desc:
        raise ValidationError("La descripción debe ser una sola línea.")
    return desc


def validate_icon(path: str, index: int) -> tuple[str, int]:
    if not path:
        return "", 0
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"El archivo de icono no existe:\n{p}")
    if p.suffix.lower() not in ICON_EXTS:
        raise ValidationError("El icono debe ser .ico, .exe o .dll.")
    if not isinstance(index, int) or not 0 <= index <= 999:
        raise ValidationError("El índice de icono debe estar entre 0 y 999.")
    return str(p), index


def validate_output_dir(directory: str) -> str:
    p = Path(directory or "")
    if not p.is_dir():
        raise ValidationError("La carpeta de destino no existe.")
    return str(p)


def validate_working_dir(directory: str) -> str:
    if not directory:
        return ""
    p = Path(directory)
    if not p.is_dir():
        raise ValidationError("El directorio de trabajo no existe.")
    return str(p)
