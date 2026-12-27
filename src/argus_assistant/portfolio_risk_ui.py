from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QDoubleSpinBox,QPushButton,QPlainTextEdit
from .portfolio_risk import analyse,KINDS


class PortfolioRiskPage(QWidget):
    def __init__(self,service,runtime=None):
        super().__init__()
        self.service=service
        self.runtime=runtime
        self.workspace_locked=False
        self.exposure_dialog=None
        layout=QVBoxLayout(self)
        note=QLabel("Recorded price concentration and hypothetical price change by asset type, not a risk rating, market forecast or investment recommendation. Unpriced holdings and underlying fund exposure are excluded; currencies are not converted.")
        note.setWordWrap(True)
        layout.addWidget(note)
        row=QHBoxLayout()
        self.inputs={}
        for kind in KINDS:
            widget=QDoubleSpinBox()
            widget.setRange(-100,100)
            widget.setDecimals(2)
            widget.setSuffix("%")
            self.inputs[kind]=widget
            row.addWidget(QLabel(kind))
            row.addWidget(widget)
        layout.addLayout(row)
        run=QPushButton("Calculate concentration and scenario")
        run.clicked.connect(self.refresh)
        layout.addWidget(run)
        if runtime is not None:
            historical=QPushButton("Historical scenario risk (local CSV)")
            historical.clicked.connect(self.open_historical)
            layout.addWidget(historical)
        self.exposure_button=QPushButton("User-classified sector and company exposure")
        self.exposure_button.clicked.connect(self.open_exposure)
        layout.addWidget(self.exposure_button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        self.exposure_button.setEnabled(not locked)
        if locked:
            self.output.clear()
            if self.exposure_dialog is not None:self.exposure_dialog.reject()

    def open_exposure(self):
        if self.workspace_locked:return
        from .portfolio_exposure_ui import ExposureDialog
        try:dialog=ExposureDialog(self.service(),self)
        except Exception:
            self.output.setPlainText("Encrypted portfolio unavailable.")
            return
        self.exposure_dialog=dialog
        try:dialog.exec()
        finally:
            self.exposure_dialog=None
            dialog.deleteLater()

    def open_historical(self):
        from .historical_risk_ui import HistoricalRiskDialog
        dialog=HistoricalRiskDialog(self,self.runtime)
        dialog.exec()
        dialog.deleteLater()

    def refresh(self):
        if self.workspace_locked:return
        try:
            rows=analyse(self.service().holdings(),{kind:box.value() for kind,box in self.inputs.items()})
            results=[]
            for row in rows:
                lines=[f"{row['currency']} · known value {row['known']:,.2f} · unpriced holdings {row['unpriced']}",
                       f"Hypothetical value {row['scenario']:,.2f} · change {row['change']:+,.2f}"]
                if row["largest"] is None:
                    lines.append("Insufficient priced value to measure concentration.")
                else:
                    lines.append(f"Largest recorded instrument {row['largest']:.1%} · concentration index {row['hhi']:.3f} (1 = all known value in one instrument)")
                    lines.extend(f"{symbol} ({kind}): {value:.1%}" for (symbol,kind),value in sorted(row["weights"].items(),key=lambda item:item[1],reverse=True)[:20])
                    if len(row["weights"])>20:
                        lines.append(f"{len(row['weights'])-20} additional instruments not shown.")
                    lines.append("Asset types: "+", ".join(f"{kind} {value:.1%}" for kind,value in sorted(row["kind_weights"].items())))
                results.append("\n".join(lines))
            self.output.setPlainText("\n\n".join(results) or "No holdings recorded.")
        except Exception:
            self.output.setPlainText("Portfolio unavailable or invalid scenario assumptions.")
