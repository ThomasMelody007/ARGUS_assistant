from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QComboBox,QPushButton,QMessageBox
from .power_plans import list_power_plans,apply_power_plan


class PowerPlanDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.future=None
        self.current=None
        self.mode=None
        self.setWindowTitle("Windows power plan")
        self.resize(480,300)
        layout=QVBoxLayout(self)
        self.status=QLabel("Review existing Windows power plans. Changes require confirmation and can affect battery life or performance.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.plans=QComboBox()
        self.plans.setAccessibleName("Existing Windows power plan")
        layout.addWidget(self.plans)
        self.refresh=QPushButton("Read available plans and active plan")
        self.refresh.clicked.connect(self.load)
        layout.addWidget(self.refresh)
        self.apply=QPushButton("Activate selected plan")
        self.apply.clicked.connect(self.activate)
        self.apply.setEnabled(False)
        layout.addWidget(self.apply)
        close=QPushButton("Close")
        close.clicked.connect(self.reject)
        layout.addWidget(close)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def load(self):
        if self.future is not None:return
        self.current=None
        self.plans.clear()
        self.start("read",list_power_plans)

    def start(self,mode,action,*args):
        self.mode=mode
        self.refresh.setEnabled(False)
        self.plans.setEnabled(False)
        self.apply.setEnabled(False)
        self.status.setText("Reading Windows power plans…" if mode=="read" else "Applying and verifying selected plan…")
        self.future=self.runtime.tasks.submit(action,*args)
        self.timer.start()

    def activate(self):
        if self.future is not None or self.current is None:return
        target=self.plans.currentData()
        if not target:return
        if target==self.current:
            self.status.setText("This plan is already active.")
            return
        box=QMessageBox(self)
        box.setWindowTitle("Approve Windows power plan change")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText("Switch to "+self.plans.currentText()+"? This changes the active Windows plan. No other plan settings will be edited.")
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec()!=QMessageBox.StandardButton.Yes:return
        self.start("apply",apply_power_plan,target,self.current,True)

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            if self.mode=="read":
                plans,self.current=result
                for plan in plans:self.plans.addItem(plan.name,plan.ident)
                self.plans.setCurrentIndex(self.plans.findData(self.current))
                self.status.setText("Active plan: "+self.plans.currentText())
            else:
                self.current=result
                self.status.setText("Windows verified active plan: "+self.plans.currentText())
        except Exception:
            self.current=None
            self.status.setText("Power plan operation unavailable or unverified. Refresh to check current Windows state.")
        finally:
            self.future=None
            self.timer.stop()
            self.refresh.setEnabled(True)
            self.plans.setEnabled(self.current is not None)
            self.apply.setEnabled(self.current is not None)

    def done(self,result):
        self.timer.stop()
        super().done(result)
