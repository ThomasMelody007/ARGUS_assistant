from PySide6.QtWidgets import (QComboBox, QDialog, QDoubleSpinBox, QHBoxLayout, QLabel,
                               QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout)
from .portfolio_exposure import SECTORS, UNKNOWN, exposure


class ExposureDialog(QDialog):
    def __init__(self, portfolio, parent=None):
        super().__init__(parent)
        self.portfolio = portfolio
        self.setWindowTitle("ARGUS · User-classified stock exposure")
        self.resize(780, 590)
        layout = QVBoxLayout(self)
        note = QLabel("Classify direct stocks manually. No inferred industry, ETF/fund look-through or live prices. "
                      "Scenario changes affect only the selected tagged stocks; unknown exposures remain unknown.")
        note.setWordWrap(True)
        layout.addWidget(note)
        row = QHBoxLayout()
        self.holdings = QComboBox()
        self.holdings.setAccessibleName("Direct stock holding")
        self.sector = QComboBox()
        self.sector.setAccessibleName("User-assigned sector")
        self.sector.addItem("Unclassified", None)
        for name in SECTORS:
            self.sector.addItem(name, name)
        row.addWidget(self.holdings, 2)
        row.addWidget(self.sector, 1)
        self.save = QPushButton("Save classification")
        self.save.clicked.connect(self.classify)
        row.addWidget(self.save)
        layout.addLayout(row)
        scenario = QHBoxLayout()
        self.selected = QComboBox()
        self.selected.setAccessibleName("Hypothetical affected sector")
        self.selected.addItems(SECTORS)
        self.shock = QDoubleSpinBox()
        self.shock.setAccessibleName("Hypothetical sector price change")
        self.shock.setRange(-100, 100)
        self.shock.setDecimals(2)
        self.shock.setSuffix("%")
        run = QPushButton("Calculate exposure and scenario")
        run.clicked.connect(self.render)
        scenario.addWidget(self.selected)
        scenario.addWidget(self.shock)
        scenario.addWidget(run)
        layout.addLayout(scenario)
        self.status = QLabel("Classifications are user-entered and stored with the encrypted holding.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        self.holdings.currentIndexChanged.connect(self.select)
        self.snapshot = {}
        self.reload()

    def reload(self, preferred=None):
        try:
            self.snapshot = {row["id"]: row for row in self.portfolio.holdings() if row["kind"] == "Stock"}
            self.holdings.clear()
            for ident, row in self.snapshot.items():
                self.holdings.addItem(f"{row['symbol']} · {row['currency']} · {row.get('sector') or 'Unclassified'}", ident)
            if preferred in self.snapshot:
                self.holdings.setCurrentIndex(self.holdings.findData(preferred))
            self.select()
            self.render()
        except Exception:
            self.status.setText("Encrypted holdings unavailable.")
            self.snapshot = {}
            self.holdings.clear()
            self.save.setEnabled(False)
            self.output.clear()

    def select(self, *_):
        hold = self.snapshot.get(self.holdings.currentData())
        self.save.setEnabled(hold is not None)
        self.sector.setCurrentIndex(max(0, self.sector.findData(hold.get("sector") if hold else None)))

    def classify(self):
        ident = self.holdings.currentData()
        holding = self.snapshot.get(ident)
        if holding is None:
            return
        sector = self.sector.currentData()
        if QMessageBox.question(self, "Review local classification",
            f"Save {sector or 'Unclassified'} for {holding['symbol']} ({holding['currency']})? "
            "This is your classification, not a verified market-data label. No prices or quantities change.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.portfolio.set_sector(ident, sector, approved=True)
            self.reload(ident)
            self.status.setText("User classification saved locally.")
        except Exception:
            self.status.setText("Classification could not be saved.")

    def render(self):
        try:
            target, rate = self.selected.currentText(), self.shock.value()
            results = exposure(self.portfolio.holdings(), target, rate)
            lines = [f"User-defined {target} price change: {rate:+.2f}%. "
                     "Partial effect only; unclassified holdings and unpriced holdings excluded from the shock."]
            for group in results:
                total = group["total"]
                lines.append(f"\n{group['currency']} · {total:,.2f} priced value · {group['unpriced']} unpriced")
                for label, value in sorted(group["values"].items()):
                    proportion = f"{value/total:.1%}" if total else "unavailable"
                    lines.append(f"{label}: {value:,.2f} ({proportion})")
                lines.append(f"Direct selected value: {group['selected_value']:,.2f} · "
                             f"hypothetical change {group['hypothetical_change']:+,.2f} · "
                             f"{group['unpriced_selected']} selected unpriced")
                lines.append("Direct stock holdings by symbol (recorded, not issuer-verified):")
                for (symbol, label), value in sorted(group["companies"].items())[:50]:
                    lines.append(f"  {symbol} · {label} · {value:,.2f}")
                if len(group["companies"]) > 50:
                    lines.append(f"  {len(group['companies'])-50} additional symbol/sector combinations not shown")
            self.output.setPlainText("\n".join(lines) if results else "No holdings recorded.")
        except Exception:
            self.output.setPlainText("Portfolio unavailable or scenario invalid.")

    def done(self, result):
        self.snapshot.clear()
        self.output.clear()
        self.holdings.clear()
        super().done(result)
