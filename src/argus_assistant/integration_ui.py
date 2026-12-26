from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QPushButton,QFileDialog,QPlainTextEdit
from .integrations import PRODUCTS,load_snapshot

class IntegrationsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout=QVBoxLayout(self)
        self.status=QLabel("No live applications connected. Import an approved aggregate snapshot or ARGUS System telemetry export.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.apps=QComboBox()
        self.apps.addItems(sorted(PRODUCTS))
        layout.addWidget(self.apps)
        button=QPushButton("Import local snapshot")
        button.clicked.connect(self.select)
        layout.addWidget(button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)

    def select(self):
        path,_=QFileDialog.getOpenFileName(self,"Select authorised local export","","JSON (*.json)")
        if not path:
            return
        try:
            result=load_snapshot(path,self.apps.currentText())
            self.output.setPlainText(f"{result.application}\n{result.mode}\nSource time: {result.timestamp or 'Unavailable'}\n\n"+"\n".join(f"{k}: {v}" for k,v in result.metrics.items()))
            self.status.setText("Imported snapshot · not live")
        except Exception:
            self.output.clear()
            self.status.setText("This export is unavailable or not compatible with the documented schema.")
