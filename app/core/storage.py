"""Persistencia JSON atómica de perfiles + exportación/importación."""
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.models import ShortcutProfile
from app.core.validation import ValidationError

log = logging.getLogger(__name__)
SCHEMA_VERSION = 1


class ProfileStorage:
    def __init__(self, file: Path):
        self.file = Path(file)
        self._profiles: dict[str, ShortcutProfile] = {}

    def load(self) -> None:
        self._profiles.clear()
        if not self.file.exists():
            return
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            for d in data.get("profiles", []):
                try:
                    p = ShortcutProfile.from_dict(d)
                    if p.name and p.target:
                        self._profiles[p.id] = p
                except (TypeError, ValueError):
                    log.warning("Perfil corrupto omitido: %r", d)
        except (json.JSONDecodeError, OSError) as e:
            log.error("No se pudo leer %s: %s", self.file, e)
            backup = self.file.with_suffix(
                f".corrupt-{datetime.now():%Y%m%d%H%M%S}.json")
            try:
                self.file.rename(backup)
                log.info("Archivo corrupto respaldado en %s", backup)
            except OSError:
                log.exception("No se pudo respaldar el archivo corrupto")

    def _save(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": SCHEMA_VERSION,
                   "profiles": [p.to_dict() for p in self._profiles.values()]}
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        os.replace(tmp, self.file)

    def all(self) -> list[ShortcutProfile]:
        return sorted(self._profiles.values(), key=lambda p: p.name.casefold())

    def get(self, profile_id: str) -> ShortcutProfile | None:
        return self._profiles.get(profile_id)

    def add(self, p: ShortcutProfile) -> None:
        self._profiles[p.id] = p
        self._save()

    def update(self, p: ShortcutProfile) -> None:
        p.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.add(p)

    def delete(self, profile_id: str) -> None:
        self._profiles.pop(profile_id, None)
        self._save()

    def duplicate(self, profile_id: str) -> "ShortcutProfile | None":
        src = self.get(profile_id)
        if not src:
            return None
        new = ShortcutProfile.from_dict(src.to_dict())
        new.id = uuid.uuid4().hex
        new.name = f"{src.name} (copia)"
        new.lnk_path = ""
        self.add(new)
        return new

    def export_to(self, path: str) -> int:
        payload = {"version": SCHEMA_VERSION, "app": "ShortcutStudio",
                   "profiles": [p.to_dict() for p in self.all()]}
        Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                               encoding="utf-8")
        return len(payload["profiles"])

    def import_from(self, path: str) -> tuple[int, int]:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            raise ValidationError(f"No se pudo leer el archivo: {e}") from e
        if not isinstance(data, dict) or not isinstance(data.get("profiles"), list):
            raise ValidationError("El archivo no tiene un formato de configuración válido.")

        added = skipped = 0
        for d in data["profiles"]:
            try:
                p = ShortcutProfile.from_dict(d)
                if not p.name or not p.target:
                    skipped += 1
                    continue
                if p.id in self._profiles:
                    p.id = uuid.uuid4().hex
                self._profiles[p.id] = p
                added += 1
            except (TypeError, ValueError, AttributeError):
                skipped += 1
        self._save()
        return added, skipped
