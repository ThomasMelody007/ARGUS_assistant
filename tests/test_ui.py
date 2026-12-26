import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.ui import MainWindow, SECTIONS

def test_navigation_and_theme(tmp_path):
    app = QApplication.instance() or QApplication([])
    runtime = Runtime.start(Config(tmp_path))
    window = MainWindow(runtime)
    try:
        window.show()
        app.processEvents()
        assert window.nav.count() == len(SECTIONS)
        window.nav.setCurrentRow(len(SECTIONS)-1)
        assert window.stack.currentIndex() == len(SECTIONS)-1
        window.theme.setCurrentText("light")
        assert runtime.config.theme() == "light"
        assert "#f2f5f7" in window.styleSheet()
    finally:
        window.close()
        runtime.close()
