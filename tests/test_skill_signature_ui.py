from hashlib import sha256
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from argus_assistant import skill_catalogue_ui
from argus_assistant.storage import get_setting
from PySide6.QtWidgets import QMessageBox


def test_signed_manifest_import_never_activates_and_requires_review(tmp_path,monkeypatch):
    manifest,signature,key=(tmp_path/n for n in ('review.json','review.sig','review.pub'))
    raw=b'{"name":"Verified review","version":1,"action":"System monitoring"}'
    private=Ed25519PrivateKey.generate()
    public=private.public_key().public_bytes_raw()
    manifest.write_bytes(raw);signature.write_bytes(private.sign(raw));key.write_bytes(public)
    db=tmp_path/'settings.db'
    active=[]
    dialog=skill_catalogue_ui.SkillCatalogueDialog(db,lambda skill:active.append(skill))
    def choices():
        paths=iter((manifest,signature,key))
        monkeypatch.setattr(skill_catalogue_ui.QFileDialog,'getOpenFileName',lambda *args:(str(next(paths)),''))
    monkeypatch.setattr(skill_catalogue_ui.QInputDialog,'getText',lambda *args:(sha256(public).hexdigest(),True))
    try:
        choices()
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.No)
        dialog.add_signed()
        assert dialog.catalogue.list()==[]
        choices()
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.Yes)
        dialog.add_signed()
        assert [s.name for s in dialog.catalogue.list()]==['Verified review']
        assert not active and get_setting(db,'installed_skill') is None
    finally:dialog.close()
