from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QFileDialog,QPlainTextEdit
from .market_correlation import compare_files,format_correlation

class MarketCorrelationDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.paths=[None,None]
        self.future=None
        self.setWindowTitle("Historical market correlation")
        self.resize(620,410)
        layout=QVBoxLayout(self)
        self.status=QLabel("Choose two CSV files with timestamp (timezone required) and positive price. This is descriptive local research, not a forecast.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.choose_buttons=[]
        self.path_labels=[]
        for i in range(2):
            row=QHBoxLayout()
            button=QPushButton(f"Choose series {'AB'[i]}")
            button.clicked.connect(lambda checked=False,index=i:self.choose(index))
            self.choose_buttons.append(button)
            label=QLabel("No file selected")
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            self.path_labels.append(label)
            row.addWidget(button)
            row.addWidget(label,1)
            layout.addLayout(row)
        self.interval=QComboBox()
        self.interval.addItems(["hourly","daily"])
        layout.addWidget(self.interval)
        self.run=QPushButton("Compare historical returns")
        self.run.setEnabled(False)
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)

    def choose(self,index):
        if self.future is not None:return
        path,_=QFileDialog.getOpenFileName(self,"Choose historical price CSV","","CSV (*.csv)")
        if path:
            self.paths[index]=path
            self.path_labels[index].setText(path)
            self.output.clear()
            self.run.setEnabled(all(self.paths))

    def start(self):
        if not all(self.paths) or self.future is not None:return
        self.output.clear()
        self.run.setEnabled(False)
        self.interval.setEnabled(False)
        for button in self.choose_buttons:button.setEnabled(False)
        self.status.setText("Comparing matching UTC return periods locally…")
        self.future=self.runtime.tasks.submit(compare_files,*self.paths,self.interval.currentText())
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.output.setPlainText(format_correlation(self.future.result()))
            self.status.setText("Historical comparison complete. Review overlap and omitted periods.")
        except Exception:
            self.status.setText("Comparison unavailable. Check CSV size, chronological timestamps, cadence and positive prices.")
        self.future=None
        self.timer.stop()
        self.run.setEnabled(True)
        self.interval.setEnabled(True)
        for button in self.choose_buttons:button.setEnabled(True)

    def done(self,result):
        self.timer.stop()
        super().done(result)
