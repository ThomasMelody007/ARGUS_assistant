import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from datetime import datetime,timedelta,timezone
from PySide6.QtWidgets import QApplication,QFileDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.anomalies_ui import AnomalyDialog

def test_anomaly_ui_reports_scored_history(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    path=tmp_path/"research.csv"
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    path.write_text("timestamp,feature,price\n"+"\n".join(f"{(start+timedelta(days=i)).isoformat()},{100 if i==22 else i%7},{100+i*.5+i%3*.2}" for i in range(30)))
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *a:(str(path),""))
    dialog=AnomalyDialog(runtime)
    try:
        dialog.start()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert dialog.table.rowCount()>0
        assert "undefined" in dialog.status.text()
        assert "does not predict returns" in dialog.status.text()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
