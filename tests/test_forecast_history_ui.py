import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from datetime import datetime,timedelta,timezone
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.forecast import evaluate_file
from argus_assistant.forecast_history import ForecastHistory
from argus_assistant.forecast_history_ui import ForecastHistoryDialog
from test_preferences import FakeVault

def test_opt_in_benchmark_history(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/"data.csv"
    start=datetime(2020,1,1,tzinfo=timezone.utc)
    path.write_text("timestamp,feature,price\n"+"".join(f"{(start+timedelta(days=i)).isoformat()},{i%7},{100+i*.4}\n" for i in range(60)))
    history=ForecastHistory(tmp_path/"forecast.db",FakeVault())
    report=evaluate_file(path)
    dialog=ForecastHistoryDialog(history,report)
    try:
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.save_current()
        assert dialog.items.count()==0
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.save_current()
        assert dialog.items.count()==1
        dialog.items.setCurrentRow(0)
        assert report["dataset_sha256"] in dialog.summary.toPlainText()
        assert "Holdout MAE" in dialog.summary.toPlainText()
        dialog.delete()
        assert dialog.items.count()==0
    finally:
        dialog.close()
