from dataclasses import dataclass
from enum import Enum
import keyring

class Risk(Enum):
    READ_LOCAL = "read_local"
    SENSITIVE = "sensitive"
    EXTERNAL = "external"

@dataclass(frozen=True)
class Request:
    action: str
    risk: Risk

def authorize(request: Request, approved: bool = False) -> bool:
    return request.risk is Risk.READ_LOCAL or approved is True

class Credentials:
    service = "ARGUS Assistant"
    def store(self, name: str, secret: str):
        if not name or not secret:
            raise ValueError("Credential name and secret required")
        keyring.set_password(self.service, name, secret)
    def get(self, name: str):
        return keyring.get_password(self.service, name)
    def delete(self, name: str):
        keyring.delete_password(self.service, name)
