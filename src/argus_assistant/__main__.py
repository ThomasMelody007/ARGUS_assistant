import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from .runtime import Runtime
from .ui import MainWindow

def main():
    smoke = "--smoke-test" in sys.argv
    app = QApplication([arg for arg in sys.argv if arg != "--smoke-test"])
    try:
        runtime = Runtime.start()
    except Exception:
        if not smoke:
            QMessageBox.critical(None, "ARGUS Assistant", "Could not start local storage. Check application.log and available disk space.")
        return 1
    try:
        window = MainWindow(runtime)
        window.show()
        if smoke:
            QTimer.singleShot(200, app.quit)
        return app.exec()
    finally:
        runtime.close()

if __name__ == "__main__":
    sys.exit(main())
