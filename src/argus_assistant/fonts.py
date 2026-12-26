from pathlib import Path
from PySide6.QtGui import QFontDatabase,QFont
from PySide6.QtWidgets import QApplication

def apply_application_font():
    root=Path(__file__).parent/"assets"
    family=None
    for name in ("OpenSans-Regular.ttf","OpenSans-Bold.ttf"):
        ident=QFontDatabase.addApplicationFont(str(root/name))
        if ident>=0:
            names=QFontDatabase.applicationFontFamilies(ident)
            if names:
                family=names[0]
    family=family or "Segoe UI"
    app=QApplication.instance()
    if app is not None:
        app.setFont(QFont(family,10))
    return family
