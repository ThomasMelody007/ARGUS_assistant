from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QDialog,QHBoxLayout,QLabel,QListWidget,QMessageBox,
                               QPushButton,QVBoxLayout)
from .process_review import review_processes,request_close


class ProcessReviewDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.future=None
        self.identities=[]
        self.setWindowTitle("ARGUS · Running application review")
        self.resize(650,470)
        layout=QVBoxLayout(self)
        self.status=QLabel("Review processes from your current Windows session. Normal close only; no force termination. Background processes may have no closable window.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.rows=QListWidget()
        layout.addWidget(self.rows,1)
        actions=QHBoxLayout()
        self.refresh=QPushButton("Refresh processes")
        self.refresh.clicked.connect(self.collect)
        actions.addWidget(self.refresh)
        self.close_app=QPushButton("Request normal close")
        self.close_app.clicked.connect(self.request)
        self.close_app.setEnabled(False)
        actions.addWidget(self.close_app)
        layout.addLayout(actions)
        self.rows.currentRowChanged.connect(lambda row:self.close_app.setEnabled(self.future is None and row>=0))
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def collect(self):
        if self.future is not None:return
        self.rows.clear()
        self.identities=[]
        self.refresh.setEnabled(False)
        self.close_app.setEnabled(False)
        self.status.setText("Reviewing current-session process identities…")
        self.operation="review"
        self.future=self.runtime.tasks.submit(review_processes)
        self.timer.start()

    def request(self):
        row=self.rows.currentRow()
        if self.future is not None or not 0<=row<len(self.identities):return
        identity=self.identities[row]
        if QMessageBox.question(self,"Confirm normal close",f"Request a normal close of {identity.name} (PID {identity.pid})? Save unsaved work if prompted. No force termination.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.status.setText("Checking identity and requesting normal closure…")
        self.refresh.setEnabled(False)
        self.close_app.setEnabled(False)
        self.operation="close"
        self.future=self.runtime.tasks.submit(request_close,identity,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            if self.operation=="review":
                self.identities=result
                for row in result:self.rows.addItem(f"{row.name} · PID {row.pid} · {row.memory/1048576:.1f} MiB")
                self.status.setText(f"{len(result)} eligible processes reviewed (maximum 500). Select an application; it may have no visible window.")
            else:
                self.status.setText(f"Normal close requested for {result} window(s); this does not mean the process exited." if result else "No eligible visible window. No process was forcibly terminated.")
        except Exception:
            self.status.setText("Process review or normal close unavailable. Refresh before trying again.")
        self.future=None
        self.timer.stop()
        self.refresh.setEnabled(True)
        self.close_app.setEnabled(self.rows.currentRow()>=0)

    def done(self,result):
        self.timer.stop()
        super().done(result)
