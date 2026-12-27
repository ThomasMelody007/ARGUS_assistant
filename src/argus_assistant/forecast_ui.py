from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFileDialog,QTableWidget,QTableWidgetItem,QAbstractItemView,QMessageBox
from .forecast import evaluate_file,explain_report

class ForecastPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        self.workspace_locked=False
        self.discard=False
        self.last_report=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Research-only benchmark. Import chronological CSV with timestamp, feature and price. Each feature must have been available at its timestamp. No trading actions.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.run_button=QPushButton("Evaluate historical CSV")
        self.run_button.clicked.connect(self.run)
        actions=QHBoxLayout()
        actions.addWidget(self.run_button)
        anomalies=QPushButton("Historical anomalies")
        anomalies.clicked.connect(self.open_anomalies)
        actions.addWidget(anomalies)
        history=QPushButton("Benchmark history")
        history.clicked.connect(self.open_history)
        actions.addWidget(history)
        correlation=QPushButton("Market correlation")
        correlation.clicked.connect(self.open_correlation)
        actions.addWidget(correlation)
        layout.addLayout(actions)
        explain=QPushButton("Explain historical model and evidence")
        explain.clicked.connect(self.explain)
        layout.addWidget(explain)
        replay=QPushButton("Historical paper trading")
        replay.clicked.connect(self.open_replay)
        layout.addWidget(replay)
        self.metrics=QLabel("No evaluated dataset")
        self.metrics.setWordWrap(True)
        layout.addWidget(self.metrics)
        self.table=QTableWidget(0,6)
        self.table.setHorizontalHeaderLabels(["Feature time","Outcome time","Predicted return","Actual return","Band low","Band high"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(200)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.discard=True
            self.last_report=None
            self.table.setRowCount(0)
            self.metrics.setText("No evaluated dataset")
            self.status.setText("Historical data preview cleared for privacy lock.")
            if self.future is not None:self.future.cancel()
        self.run_button.setEnabled(not locked and self.future is None)

    def explain(self):
        if self.workspace_locked:return
        if self.last_report is None:
            self.status.setText("Evaluate a dataset before explaining the model.")
            return
        box=QMessageBox(self)
        box.setWindowTitle("Historical evidence explanation")
        box.setText(explain_report(self.last_report))
        box.exec()

    def open_replay(self):
        if self.workspace_locked:return
        from .paper_replay_ui import PaperReplayDialog
        dialog=PaperReplayDialog(self)
        dialog.exec()
        dialog.deleteLater()

    def open_correlation(self):
        if self.workspace_locked:return
        from .market_correlation_ui import MarketCorrelationDialog
        dialog=MarketCorrelationDialog(self.runtime,self)
        dialog.exec()
        dialog.deleteLater()

    def open_history(self):
        if self.workspace_locked:return
        from .forecast_history import ForecastHistory
        from .forecast_history_ui import ForecastHistoryDialog
        from .security import Credentials
        history=ForecastHistory(self.runtime.config.root/"forecast.db",Credentials())
        dialog=ForecastHistoryDialog(history,self.last_report,self)
        dialog.exec()
        dialog.deleteLater()

    def open_anomalies(self):
        if self.workspace_locked:return
        from .anomalies_ui import AnomalyDialog
        dialog=AnomalyDialog(self.runtime,self)
        dialog.exec()
        dialog.timer.stop()
        dialog.deleteLater()

    def run(self):
        if self.workspace_locked or self.future is not None:
            return
        path,_=QFileDialog.getOpenFileName(self,"Select historical research dataset","","CSV (*.csv)")
        if path and not self.workspace_locked:
            self.discard=False
            self.run_button.setEnabled(False)
            self.last_report=None
            self.status.setText("Evaluating chronological holdout locally…")
            self.future=self.runtime.tasks.submit(evaluate_file,path)
            self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():
            return
        if self.discard or self.workspace_locked:
            self.future=None
            self.timer.stop()
            self.run_button.setEnabled(not self.workspace_locked)
            self.status.setText("Pending historical preview discarded.")
            return
        try:
            report=self.future.result()
            def corr(value):return "undefined" if value is None else f"{value:.3f}"
            self.metrics.setText(f"Train: {report['train_count']} · calibration: {report['calibration_count']} · holdout: {report['test_count']}\nModel MAE {report['mae']*100:.3f} percentage points · zero-return MAE {report['zero_return_mae']*100:.3f} · training-mean MAE {report['mean_return_mae']*100:.3f}\nFeature/next-return correlation: train {corr(report['train_correlation'])} · holdout {corr(report['test_correlation'])}\nEmpirical error band: ±{report['error_radius']*100:.2f} percentage points · 80% calibration target · observed holdout coverage {report['observed_coverage']:.0%}")
            rows=report["results"]
            self.table.setRowCount(len(rows))
            for index,row in enumerate(rows):
                for col,value in enumerate((row["feature_at"],row["outcome_at"],f"{row['prediction']:.3%}",f"{row['actual']:.3%}",f"{row['low']:.3%}",f"{row['high']:.3%}")):
                    self.table.setItem(index,col,QTableWidgetItem(value))
            self.last_report=report
            self.status.setText("Historical evaluation only. The app cannot verify when imported features were actually available. Error bands use earlier calibration data; historical coverage is not a guarantee of future coverage or performance.")
        except Exception:
            self.last_report=None
            self.metrics.setText("No valid evaluated dataset")
            self.table.setRowCount(0)
            self.status.setText("Evaluation failed. Require at least 31 unique chronological rows, finite values, valid time zones and variable training features.")
        self.future=None
        self.timer.stop()
        self.run_button.setEnabled(not self.workspace_locked)
