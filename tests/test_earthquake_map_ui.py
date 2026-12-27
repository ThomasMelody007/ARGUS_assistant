import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication, QMessageBox
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.earthquake_map import MapSnapshot, Quake
from argus_assistant.earthquake_map_ui import EarthquakeMapDialog

def test_native_map_layers_and_approval(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    runtime = Runtime.start(Config(tmp_path/"app"))
    calls = []
    class Client:
        def fetch_map(self, approved=False):
            calls.append(approved)
            events = (Quake("one", -10, 10, 15, 5.2, "Test larger", "2026-12-27T00:00:00+00:00"),
                      Quake("two", 20, 10, 10, 3.1, "Test smaller", "2026-12-27T00:00:00+00:00"))
            return MapSnapshot(events, 1, 3, "2026-12-27", "2026-12-27", "Fixture")
    dialog = EarthquakeMapDialog(runtime, client=Client())
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect()
        assert calls == []
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls == [True]
        assert dialog.rows.count() == 2
        assert "1 omitted" in dialog.status.text()
        dialog.strong.setChecked(False)
        assert dialog.rows.count() == 1
        dialog.rows.setCurrentRow(0)
        assert "Test smaller" in dialog.detail.text()
        dialog.show()
        app.processEvents()
        assert not dialog.canvas.grab().isNull()
        dialog.canvas.set_globe(True)
        assert not dialog.canvas.grab().isNull()
        assert dialog.canvas.globe_point(180,-20)[1] is False
        assert dialog.canvas.globe_point(0,20)[1] is True
    finally:
        dialog.close()
        runtime.close()
