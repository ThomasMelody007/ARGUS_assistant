from decimal import Decimal
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QProgressBar,QScrollArea,QWidget
from .portfolio_allocation import allocation_by_kind


def _label(text):
    label=QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


class AllocationDialog(QDialog):
    def __init__(self,portfolio,parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recorded asset allocation")
        self.resize(480,500)
        layout=QVBoxLayout(self)
        layout.addWidget(_label("Recorded priced holdings by asset type. Each currency is separate; no FX conversion or live price refresh. Unpriced holdings are excluded."))
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        content=QWidget()
        body=QVBoxLayout(content)
        self.bars=[]
        self.labels=[]
        try:
            groups=allocation_by_kind(portfolio.holdings())
        except Exception:
            groups=[]
            body.addWidget(_label("Encrypted portfolio unavailable. No chart generated."))
        else:
            if not groups:
                body.addWidget(_label("No recorded holdings."))
        for group in groups:
            currency=group["currency"]
            header=_label(f"{currency} {group['total']:,.2f} recorded · {group['unpriced']} unpriced")
            body.addWidget(header)
            self.labels.append(header)
            if not group["total"]:
                line=_label("No positive recorded value; percentages unavailable.")
                body.addWidget(line)
                self.labels.append(line)
            for row in group["rows"]:
                percent=row["percent"]
                display="Unavailable" if percent is None else "<0.1%" if 0<percent<Decimal("0.1") else f"{percent:.1f}%"
                line=_label(f"{row['kind']} · {currency} {row['value']:,.2f} · {display}")
                body.addWidget(line)
                self.labels.append(line)
                if percent is not None:
                    bar=QProgressBar()
                    bar.setRange(0,1000)
                    bar.setValue(round(percent*10))
                    bar.setTextVisible(False)
                    bar.setAccessibleName(f"{currency} {row['kind']} allocation {display}")
                    body.addWidget(bar)
                    self.bars.append(bar)
        body.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll,1)
