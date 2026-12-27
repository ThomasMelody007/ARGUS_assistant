from PySide6.QtWidgets import QApplication, QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.disaster_map import Hazard, HazardMap
from argus_assistant.earthquake_map import Quake, MapSnapshot
from argus_assistant.unified_map_ui import UnifiedHazardDialog


def test_source_separated_map(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    runtime = Runtime.start(Config(tmp_path / "app"))
    calls = []

    class Client:
        def __init__(self, source, snapshot):
            self.source, self.snapshot = source, snapshot

        def fetch_map(self, approved=False):
            calls.append((self.source, approved))
            return self.snapshot

    stamp = "2026-12-27T00:00:00+00:00"
    quake = Quake("1", 2, 3, 4, 5, "Fixture seismic", stamp)
    hazard = Hazard("EQ", "1", "orange", 2, 3, "Fixture hazard")
    clients = {
        "USGS": Client("USGS", MapSnapshot((quake,), 1, 2, stamp, stamp, "fixture")),
        "GDACS": Client("GDACS", HazardMap((hazard,), 1, 0, stamp, None, "fixture")),
    }
    dialog = UnifiedHazardDialog(runtime, clients=clients)
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect("USGS")
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
        dialog.collect("GDACS")
        assert not calls
        monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
        dialog.collect("USGS")
        dialog.futures["USGS"].result(timeout=5)
        dialog.poll()
        assert calls == [("USGS", True)]
        assert "—" in dialog.layers["GDACS-EQ"].text()
        assert dialog.rows.count() == 1
        dialog.collect("GDACS")
        dialog.futures["GDACS"].result(timeout=5)
        dialog.poll()
        assert dialog.rows.count() == 2
        assert "1 mapped / 2 reported" in dialog.status["USGS"].text()
        assert "1 mapped / 1 reported" in dialog.status["GDACS"].text()
        dialog.layers["USGS-large"].setChecked(False)
        assert dialog.rows.count() == 1
        dialog.rows.setCurrentRow(0)
        assert "GDACS" in dialog.detail.text()
        dialog.canvas.set_globe(True)
        dialog.show()
        app.processEvents()
        assert not dialog.canvas.grab().isNull()
    finally:
        dialog.close()
        runtime.close()
