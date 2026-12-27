"""Detached Ed25519 signatures for the exact bytes of declarative skill manifests.

Authenticity is only with respect to a separately trusted public key fingerprint.
The signature is never an authorization to activate a workflow.
"""
from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .automation import Skill,Workflow,parse_skill
from .file_management import _regular_path


@dataclass(frozen=True)
class VerifiedSkill:
    skill: Skill|Workflow
    manifest_sha256: str
    signer_sha256: str


def _read(path,limit):
    with _regular_path(path).open('rb') as stream:raw=stream.read(limit+1)
    if len(raw)>limit:raise ValueError('Signature input exceeds size limit')
    return raw


def verify_manifest(manifest_path,signature_path,public_key_path,expected_fingerprint):
    if not isinstance(expected_fingerprint,str) or not re.fullmatch(r'[a-fA-F0-9]{64}',expected_fingerprint):
        raise ValueError('Enter the separately verified public key SHA-256 fingerprint')
    raw=_read(manifest_path,8192)
    signature=_read(signature_path,64)
    key=_read(public_key_path,32)
    if len(key)!=32 or len(signature)!=64:raise ValueError('Raw Ed25519 key or signature has invalid size')
    fingerprint=sha256(key).hexdigest()
    if not compare_digest(fingerprint,expected_fingerprint.lower()):raise ValueError('Public key fingerprint mismatch')
    try:Ed25519PublicKey.from_public_bytes(key).verify(signature,raw)
    except InvalidSignature as exc:raise ValueError('Signature verification failed') from exc
    # Verify and parse the same exact byte buffer. A valid signature cannot
    # override the manifest parser or read-only action allowlist.
    skill=parse_skill(raw)
    return VerifiedSkill(skill,sha256(raw).hexdigest(),fingerprint)
