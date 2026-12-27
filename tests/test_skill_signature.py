from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import tempfile,unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from argus_assistant.skill_signature import verify_manifest
from argus_assistant.skill_sdk import main


class SkillSignatureTests(unittest.TestCase):
    def test_actual_signature_rejects_mutation_wrong_key_and_invalid_action(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            manifest,signature,key=(root/n for n in ('example.json','example.sig','example.pub'))
            private=Ed25519PrivateKey.generate()
            rawkey=private.public_key().public_bytes_raw()
            key.write_bytes(rawkey)
            fingerprint=sha256(rawkey).hexdigest()
            original=b'{"name":"Review","version":1,"action":"System monitoring"}'
            manifest.write_bytes(original)
            signature.write_bytes(private.sign(original))
            verified=verify_manifest(manifest,signature,key,fingerprint)
            self.assertEqual(verified.skill.name,'Review')
            self.assertEqual(verified.manifest_sha256,sha256(original).hexdigest())
            with redirect_stdout(StringIO()):self.assertEqual(main(['verify',str(manifest),'--signature',str(signature),'--public-key',str(key),'--fingerprint',fingerprint]),0)
            with self.assertRaises(ValueError):verify_manifest(manifest,signature,key,'0'*64)
            manifest.write_bytes(original+b' ')
            with self.assertRaises(ValueError):verify_manifest(manifest,signature,key,fingerprint)
            invalid=b'{"name":"Review","version":1,"action":"Execute shell"}'
            manifest.write_bytes(invalid)
            signature.write_bytes(private.sign(invalid))
            with self.assertRaises(ValueError):verify_manifest(manifest,signature,key,fingerprint)
