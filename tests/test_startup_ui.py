import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.startup_ui import startup_splash,startup_status

def test_startup_splash_real_status():
    app=QApplication.instance() or QApplication([])
    splash=startup_splash()
    try:
        assert not splash.pixmap().isNull()
        startup_status(splash,"Opening local workspace…")
        assert splash.message()=="Opening local workspace…"
    finally:splash.close()
