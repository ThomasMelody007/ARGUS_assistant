"""Password-authenticated outer backup envelope. Vault keys remain separate."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from .backup import create_backup,verify_backup,restore_to_new_folder

MAGIC=b"ARGUSBAK\x01"
MAX_ZIP=128*1024*1024
HEADER_LEN=len(MAGIC)+16+12


def _key(password,salt):
    if not isinstance(password,str) or not 12<=len(password)<=256:
        raise ValueError("Use a backup passphrase of 12–256 characters.")
    return Scrypt(salt=salt,length=32,n=2**17,r=8,p=1).derive(password.encode("utf-8"))


def create_encrypted_backup(root,target,password):
    target=Path(target)
    if target.suffix.lower()!=".argusbackup" or target.exists():
        raise ValueError("Choose a new .argusbackup file.")
    salt,nonce=os.urandom(16),os.urandom(12)
    header=MAGIC+salt+nonce
    key=_key(password,salt)
    with TemporaryDirectory(prefix="argus-encrypted-backup-") as folder:
        path=Path(folder)/"data.zip"
        count=create_backup(root,path)
        if path.stat().st_size>MAX_ZIP:raise ValueError("Encrypted backup exceeds 128 MiB limit.")
        plaintext=path.read_bytes()
        encrypted=AESGCM(key).encrypt(nonce,plaintext,header)
        del plaintext
        created=False
        try:
            with target.open("xb") as stream:
                created=True
                stream.write(header)
                stream.write(encrypted)
        except Exception:
            if created:target.unlink(missing_ok=True)
            raise
    return count


@contextmanager
def _authenticated_zip(path,password):
    path=Path(path)
    with path.open("rb") as source:
        header=source.read(HEADER_LEN)
        payload=source.read(MAX_ZIP+17)
        if not header.startswith(MAGIC) or len(header)!=HEADER_LEN or len(payload)<16 or len(payload)>MAX_ZIP+16:
            raise ValueError("Encrypted backup format or size is invalid.")
    salt,nonce=header[len(MAGIC):len(MAGIC)+16],header[-12:]
    try:
        plaintext=AESGCM(_key(password,salt)).decrypt(nonce,payload,header)
    except InvalidTag as exc:
        raise ValueError("Backup authentication failed (wrong passphrase or changed file).") from exc
    # Only parse authenticated plaintext. Local temporary files are removed after use.
    with TemporaryDirectory(prefix="argus-authenticated-backup-") as folder:
        zip_path=Path(folder)/"data.zip"
        zip_path.write_bytes(plaintext)
        del plaintext
        yield zip_path


def verify_encrypted_backup(path,password):
    with _authenticated_zip(path,password) as archive:
        return verify_backup(archive)


def restore_encrypted_backup(path,password,parent,name,approved=False):
    if approved is not True:raise PermissionError("Explicit recovery approval required.")
    with _authenticated_zip(path,password) as archive:
        return restore_to_new_folder(archive,parent,name,approved=True)
