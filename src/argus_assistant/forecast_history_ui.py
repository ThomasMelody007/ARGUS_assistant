from PySide6.QtCore import Qt
from .forecast_history import compare_prior
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QListWidget,QListWidgetItem,QPlainTextEdit,QMessageBox,QLineEdit

class ForecastHistoryDialog(QDialog):
    def __init__(self,history,report=None,parent=None):
        super().__init__(parent)
        self.history=history
        self.report=report
        self.records={}
        self.setWindowTitle("Historical benchmark history")
        self.resize(640,480)
        layout=QVBoxLayout(self)
        self.status=QLabel("Encrypted local summaries only. Historical evaluation is not a future prediction.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.series=QLineEdit()
        self.series.setMaxLength(80)
        self.series.setPlaceholderText("Optional comparison series label (same feature/instrument only)")
        layout.addWidget(self.series)
        self.save=QPushButton("Save current benchmark summary")
        self.save.setEnabled(report is not None)
        self.save.clicked.connect(self.save_current)
        layout.addWidget(self.save)
        self.items=QListWidget()
        self.items.currentItemChanged.connect(self.select)
        layout.addWidget(self.items)
        self.summary=QPlainTextEdit()
        self.summary.setReadOnly(True)
        layout.addWidget(self.summary,1)
        self.remove=QPushButton("Remove selected summary")
        self.remove.setEnabled(False)
        self.remove.clicked.connect(self.delete)
        layout.addWidget(self.remove)
        self.refresh()

    def refresh(self):
        try:records=self.history.list()
        except Exception:
            self.status.setText("Encrypted benchmark history unavailable. Existing data was preserved.")
            self.save.setEnabled(False)
            return
        self.records={r["id"]:r for r in records}
        self.items.clear()
        self.summary.clear()
        self.remove.setEnabled(False)
        for record in records:
            item=QListWidgetItem(f"{record['saved_at']} · {record['dataset_sha256'][:12]}")
            item.setData(Qt.ItemDataRole.UserRole,record["id"])
            self.items.addItem(item)

    def save_current(self):
        if self.report is None:return
        if QMessageBox.question(self,"Retain benchmark","Save encrypted methodology, dataset hash, date range and error/coverage metrics locally? No raw rows or source filename are retained.")!=QMessageBox.StandardButton.Yes:return
        try:
            added=self.history.save({**self.report,"series_label":self.series.text()},True)
            self.refresh()
            self.status.setText("Benchmark summary saved locally." if added else "This benchmark summary is already saved.")
        except Exception:
            self.status.setText("Could not retain summary. History may be full or unavailable.")

    def select(self,item,previous=None):
        self.remove.setEnabled(item is not None)
        if item is None:
            self.summary.clear()
            return
        record=self.records.get(item.data(Qt.ItemDataRole.UserRole))
        if record is None:return
        self.summary.setPlainText("\n".join((
            f"Dataset SHA-256: {record['dataset_sha256']}",
            f"Method: {record['method']}",
            f"Input range (UTC): {record['input_start']} to {record['input_end']}",
            f"Input rows: {record['input_count']}",
            f"Train/calibration/holdout: {record['train_count']} / {record['calibration_count']} / {record['test_count']}",
            f"Holdout MAE: {record['mae']*100:.4f} percentage points",
            f"Zero-return baseline MAE: {record['zero_return_mae']*100:.4f}",
            f"Training-mean baseline MAE: {record['mean_return_mae']*100:.4f}",
            f"Observed holdout coverage: {record['observed_coverage']:.1%} (calibration target {record['target_coverage']:.0%})",
            f"Comparison series: {record.get('series_label','not assigned')} · cadence seconds: {record.get('cadence_seconds','irregular/unknown')}",
            compare_prior(record,list(self.records.values())),
            "Source availability is user-supplied; historical outcomes do not guarantee future performance.",
        )))

    def delete(self):
        item=self.items.currentItem()
        if item is None:return
        if QMessageBox.question(self,"Remove historical summary","Remove this encrypted benchmark summary?")!=QMessageBox.StandardButton.Yes:return
        try:
            self.history.remove(item.data(Qt.ItemDataRole.UserRole),True)
            self.refresh()
            self.status.setText("Summary removed.")
        except Exception:
            self.status.setText("Could not remove summary.")
