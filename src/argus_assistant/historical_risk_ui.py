from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QComboBox,QDialog,QDoubleSpinBox,QFileDialog,QHBoxLayout,
                               QLabel,QPlainTextEdit,QPushButton,QVBoxLayout)
from .historical_risk import assess_files,report


class HistoricalRiskDialog(QDialog):
    def __init__(self,parent=None,runtime=None):
        super().__init__(parent)
        self.runtime=runtime
        self.future=None
        self.setWindowTitle("Historical portfolio scenario risk")
        self.resize(760,560)
        layout=QVBoxLayout(self)
        self.status=QLabel("Select 1–5 local price CSVs (timestamp, price), comparable adjusted prices in the same currency. Set hypothetical positive weights totalling 100%; no live portfolio data.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.inputs=[]
        for i in range(5):
            row=QHBoxLayout()
            choose=QPushButton(f"Choose price file {i+1}")
            choose.clicked.connect(lambda checked=False,index=i:self.choose(index))
            row.addWidget(choose)
            weight=QDoubleSpinBox()
            weight.setRange(0,100)
            weight.setDecimals(2)
            weight.setSuffix("%")
            weight.setValue(100 if i==0 else 0)
            row.addWidget(weight)
            label=QLabel("None selected")
            row.addWidget(label,1)
            layout.addLayout(row)
            self.inputs.append([None,choose,weight,label])
        self.interval=QComboBox()
        self.interval.addItems(["daily","hourly"])
        layout.addWidget(self.interval)
        self.run=QPushButton("Assess matched historical periods")
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)

    def choose(self,index):
        path,_=QFileDialog.getOpenFileName(self,"Choose local price CSV","","CSV (*.csv)")
        if path:
            self.inputs[index][0]=path
            self.inputs[index][3].setText(Path(path).name)

    def start(self):
        if self.future is not None:return
        active=[r for r in self.inputs if r[2].value()>0]
        if not active or any(r[0] is None for r in active):
            self.status.setText("Select a price file for each positive weight.")
            return
        paths=[r[0] for r in active]
        weights=[r[2].value() for r in active]
        if abs(sum(weights)-100)>1e-6:
            self.status.setText("Weights must total 100%.")
            return
        self.cadence=self.interval.currentText()
        self.run.setEnabled(False)
        self.interval.setEnabled(False)
        for _,button,weight,_ in self.inputs:
            button.setEnabled(False)
            weight.setEnabled(False)
        self.output.clear()
        self.status.setText("Comparing exact dated returns locally…")
        self.future=self.runtime.tasks.submit(assess_files,paths,weights,self.cadence)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.output.setPlainText(report(self.future.result(),self.cadence))
            self.status.setText("Historical scenario complete. Review the assumptions and coverage.")
        except ValueError as exc:
            self.status.setText(str(exc))
        except Exception:
            self.status.setText("Price data unavailable or invalid.")
        self.future=None
        self.timer.stop()
        self.run.setEnabled(True)
        self.interval.setEnabled(True)
        for _,button,weight,_ in self.inputs:
            button.setEnabled(True)
            weight.setEnabled(True)

    def done(self,result):
        self.timer.stop()
        super().done(result)
