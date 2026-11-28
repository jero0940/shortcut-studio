"""Modelos de datos serializables."""
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

# Estilos de ventana admitidos por WScript.Shell (valores reales del shell).
WINDOW_STYLES = {1: "Normal", 3: "Maximizada", 7: "Minimizada"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class AppInfo:
    """Aplicación detectada o seleccionada por el usuario."""
    name: str
    path: str
    source: str = ""
    arguments: str = ""


@dataclass
class ShortcutProfile:
    """Configuración persistida de un acceso directo personalizado."""
    name: str
    target: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    arguments: str = ""
    working_dir: str = ""
    description: str = ""
    icon_path: str = ""
    icon_index: int = 0
    window_style: int = 1
    lnk_path: str = ""
    original_name: str = ""
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ShortcutProfile":
        allowed = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in data.items() if k in allowed})
