from dataclasses import dataclass
from enum import Enum
import sys

class Risk(Enum):
    READ_LOCAL = "read_local"
    SENSITIVE = "sensitive"
    EXTERNAL = "external"

@dataclass(frozen=True)
class Request:
    action: str
    risk: Risk

def authorize(request: Request, approved: bool = False) -> bool:
    if not isinstance(request.risk, Risk) or not request.action:
        return False
    return request.risk is Risk.READ_LOCAL or approved is True

class Credentials:
    service = "ARGUS Assistant"

    def __init__(self, backend=None):
        # Only the trusted application composition root may inject a backend.
        if backend is None:
            if sys.platform != "win32":
                raise RuntimeError("Windows Credential Manager is unavailable")
            from keyring.backends.Windows import WinVaultKeyring
            backend = WinVaultKeyring()
        self._backend = backend
    def store(self, name: str, secret: str):
        if not name or not secret:
            raise ValueError("Credential name and secret required")
        self._backend.set_password(self.service, name, secret)
    def get(self, name: str):
        return self._backend.get_password(self.service, name)
    def delete(self, name: str):
        self._backend.delete_password(self.service, name)

@dataclass(frozen=True)
class Action:
    risk: Risk
    handler: object

class ActionGate:
    """Registry defined by trusted application code, not by AI output."""
    def __init__(self, actions):
        self._actions = dict(actions)

    def run(self, name, *, approved=False, args=(), kwargs=None):
        action = self._actions.get(name)
        if action is None or not authorize(Request(name, action.risk), approved):
            raise PermissionError("Action is unavailable or requires explicit approval")
        return action.handler(*args, **(kwargs or {}))
