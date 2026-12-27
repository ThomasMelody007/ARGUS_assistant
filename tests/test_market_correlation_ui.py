import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from datetime import datetime,timedelta,timezone
from PySide6.QtWidgets import QApplication,QFileDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.market_correlation_ui import MarketCorrelationDialog

def test_two_actual_price_files(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    start=datetime(2020,1,1,tzinfo=timezone.utc)
    paths=[tmp_path/"a.csv",tmp_path/"b.csv"]
    for factor,path in enumerate(paths,1):
        path.write_text("timestamp,price\n"+"".join(f"{(start+timedelta(hours=i)).isoformat()},{(100+i+i%3)*factor}\n" for i in range(30)))
    selections=iter(paths)
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *args:(str(next(selections)),""))
    dialog=MarketCorrelationDialog(runtime)
    try:
        assert not dialog.run.isEnabled()
        dialog.choose(0)
        dialog.choose(1)
        dialog.start()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert "1.0000" in dialog.output.toPlainText()
        assert "Matching periods: 29" in dialog.output.toPlainText()
    finally:
        dialog.timer.stop()
        dialog.close()
        runtime.close()
