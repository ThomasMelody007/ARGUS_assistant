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

    def dashboard_card(self, key):
        if key not in ("workspace", "ai", "connections", "system"):
            raise ValueError("Unknown dashboard card")
        return get_setting(self.database, "dashboard_" + key, "true") == "true"

    def set_dashboard_card(self, key, enabled):
        if key not in ("workspace", "ai", "connections", "system") or type(enabled) is not bool:
            raise ValueError("Invalid dashboard preference")
        set_setting(self.database, "dashboard_" + key, "true" if enabled else "false")

    def external_allowed(self):
        """Explicit opt-in for built-in external provider requests."""
        return get_setting(self.database,"external_allowed","false")=="true"

    def set_external_allowed(self,enabled):
        if type(enabled) is not bool:
            raise ValueError("Invalid external connection preference")
        set_setting(self.database,"external_allowed","true" if enabled else "false")

    def privacy_lock_enabled(self):
        return get_setting(self.database,"privacy_lock_enabled","false")=="true"

    def set_privacy_lock_enabled(self,enabled):
        if type(enabled) is not bool:
            raise ValueError("Invalid privacy lock preference")
        set_setting(self.database,"privacy_lock_enabled","true" if enabled else "false")


    def notification_quiet(self):
        return get_setting(self.database,"notification_quiet","false")=="true"

    def set_notification_quiet(self,enabled):
        if type(enabled) is not bool:
            raise ValueError("Invalid quiet notification preference")
        set_setting(self.database,"notification_quiet","true" if enabled else "false")

    def memory_permission(self, scope):
        """Control new, individually confirmed local-AI use of saved records."""
        if scope not in ("draft", "embeddings"):
            raise ValueError("Unknown memory permission")
        return get_setting(self.database,"memory_permission_"+scope,"true")=="true"

    def set_memory_permission(self,scope,enabled):
        if scope not in ("draft","embeddings") or type(enabled) is not bool:
            raise ValueError("Invalid memory permission")
        set_setting(self.database,"memory_permission_"+scope,"true" if enabled else "false")

    def microphone_allowed(self):
        """Master permission for new microphone sessions; starts remain manual."""
        return get_setting(self.database,"microphone_allowed","true")=="true"

    def set_microphone_allowed(self,enabled):
        if type(enabled) is not bool:raise ValueError("Invalid microphone permission")
        set_setting(self.database,"microphone_allowed","true" if enabled else "false")

    def camera_allowed(self):
        return get_setting(self.database,"camera_allowed","false")=="true"

    def set_camera_allowed(self,enabled):
        if type(enabled) is not bool:raise ValueError("Invalid camera permission")
        set_setting(self.database,"camera_allowed","true" if enabled else "false")
