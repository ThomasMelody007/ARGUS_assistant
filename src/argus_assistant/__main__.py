import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel, QMessageBox
from .runtime import Runtime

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
        window = QMainWindow()
        window.setWindowTitle("ARGUS Assistant — Development build")
        window.setCentralWidget(QLabel("ARGUS Assistant\nYour personal intelligence system.\nFoundation build — advanced features not yet available."))
        window.resize(960, 640)
        window.show()
        if smoke:
            QTimer.singleShot(200, app.quit)
        return app.exec()
    finally:
        runtime.close()

if __name__ == "__main__":
    sys.exit(main())
