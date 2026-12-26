import os
from pathlib import Path
from dataclasses import dataclass
from .storage import get_setting, set_setting

@dataclass(frozen=True)
class Config:
    root: Path
    @classmethod
    def default(cls):
        return cls(Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local" / "share"))) / "ARGUS Assistant")
    @property
    def database(self):
        return self.root / "settings.db"
    def theme(self):
        value = get_setting(self.database, "theme", "dark")
        return value if value in ("dark", "light") else "dark"
    def set_theme(self, value):
        if value not in ("dark", "light"):
            raise ValueError("Unsupported theme")
        set_setting(self.database, "theme", value)
