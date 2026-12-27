from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImage
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.satellite import EarthImage, EarthImages
from argus_assistant.satellite_ui import SatelliteDialog
from PySide6.QtWidgets import QMessageBox


def test_separate_image_approval_and_render(tmp_path, monkeypatch):
    runtime = Runtime.start(Config(tmp_path / "app"))
    selected = EarthImage("epic_1b_20261226133000", "2026-12-26T13:30:00+00:00")
    calls = []
    image = QImage(32, 32, QImage.Format.Format_RGB32)
    image.fill(0xff00abcd)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "JPEG")
    jpeg = bytes(buffer.data())

    class Client:
        def fetch(self, approved=False):
            calls.append(("catalogue", approved))
            return EarthImages((selected,), "2026-12-27T00:00:00+00:00")

        def image(self, selection, approved=False):
            calls.append(("image", approved))
            assert selection == selected
            return jpeg

    dialog = SatelliteDialog(runtime, client=Client())
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect()
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls == [("catalogue", True)] and dialog.image is None
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
        dialog.load_image()
        assert len(calls) == 1
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        dialog.load_image()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls[-1] == ("image", True)
        assert dialog.image is not None and not dialog.image.isNull()
        assert selected.captured_at in dialog.status.text()
    finally:
        dialog.close()
        runtime.close()
