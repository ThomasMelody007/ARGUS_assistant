import subprocess,sys
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QLineEdit,QPushButton,QPlainTextEdit,QFileDialog,QMessageBox
from .test_runner import plan_tests,run_tests

class ProjectTestsDialog(QDialog):
    def __init__(self,runtime,root,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.root=root
        self.future=None
        self.setWindowTitle("Run trusted local project tests")
        self.resize(720,520)
        layout=QVBoxLayout(self)
        self.status=QLabel("Tests execute project code with your user permissions. Install project/test dependencies in the selected interpreter first. Only run code you trust. This is not a sandbox; tests may access local files or the network.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        folder=QLabel(f"Project: {root}")
        folder.setTextFormat(Qt.TextFormat.PlainText)
        folder.setWordWrap(True)
        layout.addWidget(folder)
        row=QHBoxLayout()
        self.interpreter=QLineEdit("" if getattr(sys,"frozen",False) else sys.executable)
        self.interpreter.setReadOnly(True)
        self.interpreter.setPlaceholderText("Select trusted Python interpreter")
        row.addWidget(self.interpreter,1)
        self.select=QPushButton("Choose Python")
        self.select.clicked.connect(self.choose)
        row.addWidget(self.select)
        layout.addLayout(row)
        self.framework=QComboBox()
        self.framework.addItems(["unittest","pytest"])
        layout.addWidget(self.framework)
        self.run=QPushButton("Review and run tests")
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName("Local test output")
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(200)

    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose trusted Python executable","","Python executable (python.exe python3.exe)")
        if path:self.interpreter.setText(path)

    def start(self):
        if self.future is not None:return
        interpreter=self.interpreter.text()
        framework=self.framework.currentText()
        try:root,args=plan_tests(self.root,interpreter,framework)
        except Exception:
            self.status.setText("Choose a trusted Python executable and a project with a regular tests folder.")
            return
        box=QMessageBox(self)
        box.setWindowTitle("Approve project code execution")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f"Project: {root}\n\nCommand: {subprocess.list2cmdline(args)}\n\nTests execute code with your permissions and may modify files or contact the network. Common credential variables are removed, but this is not isolation. The runner may stop the launched test process and its known descendants after 60 seconds or 128 KiB output. Continue only if you trust this project and interpreter.")
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec()!=QMessageBox.StandardButton.Yes:return
        self.status.setText("Running approved project tests…")
        self.output.clear()
        self.run.setEnabled(False)
        self.select.setEnabled(False)
        self.framework.setEnabled(False)
        self.future=self.runtime.tasks.submit(run_tests,root,args[0],framework,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            result=self.future.result()
            self.output.setPlainText(result.output)
            codes={"completed":"Tests exited successfully","failed":"Tests returned a nonzero exit code","timed_out":"Test time limit reached","output_limit":"Test output limit reached","no_tests":"No tests discovered"}
            self.status.setText(f"{codes.get(result.status,result.status)} · exit {result.exit_code} · {result.elapsed_seconds:.1f}s."+(" Cleanup could not be fully verified; inspect any remaining test processes." if result.cleanup_uncertain else "")+" Output stays in this session.")
        except Exception:
            self.status.setText("Could not execute approved tests. Verify interpreter, installed test dependencies and project permissions.")
        self.future=None
        self.timer.stop()
        self.run.setEnabled(True)
        self.select.setEnabled(True)
        self.framework.setEnabled(True)

    def reject(self):
        if self.future is None:
            self.timer.stop()
            super().reject()

    def closeEvent(self,event):
        if self.future is not None:event.ignore()
        else:
            self.timer.stop()
            super().closeEvent(event)
