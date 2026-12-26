import os
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel
from .storage import database

def main():
    root = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.local' / 'share'))) / 'ARGUS Assistant'
    with database(root / 'settings.db'):
        pass
    app = QApplication(sys.argv)
    window = QMainWindow()
    window.setWindowTitle('ARGUS Assistant — Development build')
    window.setCentralWidget(QLabel('ARGUS Assistant\nYour personal intelligence system.\nFoundation build — advanced features not yet available.'))
    window.resize(960, 640)
    window.show()
    return app.exec()

if __name__ == '__main__':
    sys.exit(main())
