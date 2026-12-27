import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from email.message import EmailMessage
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog,QMessageBox
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.email_import_ui import EmailImportDialog

def test_local_email_preview_and_approved_handoff(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    path=tmp_path/"message.eml"
    msg=EmailMessage();msg["Subject"]="Synthetic email";msg["From"]="private@example.test"
    msg.set_content("Please review this document.")
    msg.add_attachment(b"PRIVATE_ATTACHMENT",maintype="application",subtype="octet-stream",filename="fixture.bin")
    path.write_bytes(msg.as_bytes())
    prompts=[]
    dialog=EmailImportDialog(runtime,prompts.append)
    try:
        monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *args:(str(path),""))
        dialog.select_file()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert "private@example.test" in dialog.headers.text()
        assert "Please review" in dialog.body.toPlainText()
        assert "PRIVATE_ATTACHMENT" not in dialog.body.toPlainText()
        monkeypatch.setattr(QInputDialog,"getMultiLineText",lambda *args:("Summarise the message",True))
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.handoff()
        assert not prompts
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.handoff()
        assert "Please review this document" in prompts[0]
        assert "private@example.test" not in prompts[0]
        assert "PRIVATE_ATTACHMENT" not in prompts[0]
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
