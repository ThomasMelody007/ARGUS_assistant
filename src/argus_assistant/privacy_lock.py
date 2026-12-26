"""Local screen-privacy PIN. Windows account and vault remain the trust boundary."""
import hashlib,hmac,secrets

KEY="workspace-privacy-pin-v1"

def _valid(pin):
    return isinstance(pin,str) and len(pin)>=6 and len(pin)<=32 and pin.isascii() and pin.isdigit()

def _derive(pin,salt):
    return hashlib.scrypt(pin.encode("ascii"),salt=salt,n=2**14,r=8,p=1,dklen=32)

class PrivacyLock:
    def __init__(self,vault):
        self.vault=vault

    def configured(self):
        return self.vault.get(KEY) is not None

    def set_pin(self,pin,current=None):
        if not _valid(pin):
            raise ValueError("PIN must have 6–32 ASCII digits")
        if self.configured() and not self.verify(current):
            raise PermissionError("Existing PIN required")
        salt=secrets.token_bytes(16)
        digest=_derive(pin,salt)
        self.vault.store(KEY,salt.hex()+":"+digest.hex())

    def verify(self,pin):
        if not _valid(pin):
            return False
        stored=self.vault.get(KEY)
        if not stored:
            return False
        try:
            encoded_salt,encoded_digest=stored.split(":")
            salt=bytes.fromhex(encoded_salt)
            expected=bytes.fromhex(encoded_digest)
        except (AttributeError,ValueError):
            return False
        if len(salt)!=16 or len(expected)!=32:
            return False
        return hmac.compare_digest(_derive(pin,salt),expected)

    def disable(self,pin):
        if not self.verify(pin):
            raise PermissionError("Existing PIN required")
        self.vault.delete(KEY)
