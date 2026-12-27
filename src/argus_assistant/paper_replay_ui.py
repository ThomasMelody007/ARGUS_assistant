from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QPushButton,QPlainTextEdit,QSpinBox,QFileDialog,QMessageBox
from .paper_replay import PaperReplay

class PaperReplayDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.replay=None
        self.setWindowTitle("Historical paper trading")
        self.resize(680,500)
        layout=QVBoxLayout(self)
        self.status=QLabel("Simulation only · import timestamp,price CSV. Orders are queued at the displayed observation and filled or rejected at the next supplied observation. No live orders, execution guarantees or broker connection.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        row=QHBoxLayout()
        self.cash=QLineEdit("10000")
        self.cash.setAccessibleName("Initial fictional cash")
        self.currency=QComboBox()
        self.currency.addItems(["GBP","USD","EUR"])
        self.fee=QSpinBox()
        self.fee.setRange(0,1000)
        self.fee.setSuffix(" bps fee")
        self.fee.setValue(10)
        for widget in (QLabel("Fictional cash"),self.cash,self.currency,self.fee):row.addWidget(widget)
        layout.addLayout(row)
        self.load=QPushButton("Start new historical replay")
        self.load.clicked.connect(self.start)
        layout.addWidget(self.load)
        self.valuation=QLabel("No dataset loaded")
        self.valuation.setWordWrap(True)
        layout.addWidget(self.valuation)
        row=QHBoxLayout()
        self.side=QComboBox()
        self.side.addItems(["Buy","Sell"])
        self.quantity=QLineEdit()
        self.quantity.setPlaceholderText("Fictional units")
        self.queue=QPushButton("Queue for next observation")
        self.queue.clicked.connect(self.place)
        self.cancel=QPushButton("Cancel queued order")
        self.cancel.clicked.connect(self.cancel_order)
        for widget in (self.side,self.quantity,self.queue,self.cancel):row.addWidget(widget)
        layout.addLayout(row)
        self.advance=QPushButton("Reveal next historical observation")
        self.advance.clicked.connect(self.step)
        layout.addWidget(self.advance)
        self.log=QPlainTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log,1)
        self.render()

    def start(self):
        if self.replay is not None and QMessageBox.question(self,"Replace simulation","Discard the current in-memory simulation and start another?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        path,_=QFileDialog.getOpenFileName(self,"Choose a historical price CSV","","CSV (*.csv)")
        if not path:return
        try:
            self.replay=PaperReplay.from_file(path,self.cash.text(),self.fee.value(),self.currency.currentText())
            self.status.setText("Replay started. Currency is user-declared; future observations are not displayed. No gap filling.")
            self.render()
        except Exception:self.status.setText("Invalid historical dataset, cash or fee; current replay unchanged.")

    def place(self):
        if self.replay is None:return
        try:
            self.replay.queue(self.side.currentText(),self.quantity.text())
            self.status.setText("Fictional order queued for the next observation, not the current price.")
            self.render()
        except Exception:self.status.setText("Invalid order, insufficient units, pending order or end of replay.")

    def cancel_order(self):
        if self.replay:
            self.replay.cancel()
            self.status.setText("Queued simulation order cancelled.")
            self.render()

    def step(self):
        if self.replay is None:return
        try:
            result=self.replay.advance()
            self.status.setText(result.status if result else "Next historical observation revealed.")
            self.render()
        except ValueError:self.status.setText("Replay complete.")

    def render(self):
        replay=self.replay
        available=replay is not None and not replay.finished
        self.advance.setEnabled(available)
        self.queue.setEnabled(available and replay.pending is None)
        self.cancel.setEnabled(available and replay.pending is not None)
        if replay is None:return
        v=replay.valuation()
        current,total=replay.progress
        self.valuation.setText(f"Observation {current}/{total} · {v['time']} · price {replay.currency} {v['price']}\nCash {v['cash']:,.2f} · units {v['units']} · simulated value {v['value']:,.2f} · P&L {v['pnl']:,.2f}\nFrictionless buy-and-hold comparison {v['benchmark']:,.2f} (no execution costs).")
        lines=[f"{f.observed_at} · {f.side} {f.quantity} @ {f.price} · fee {f.fee} · {f.status} (decision {f.decided_at})" for f in replay.fills]
        if replay.pending:lines.append(f"Pending: {replay.pending[0]} {replay.pending[1]} units")
        self.log.setPlainText("\n".join(lines))
