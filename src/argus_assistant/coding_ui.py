from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog, QPlainTextEdit, QListWidget, QListWidgetItem, QInputDialog, QMessageBox, QComboBox
from .coding import inventory, read_source, python_analysis
from .coding_prompts import TASKS,prepare_coding_task
from pathlib import Path

class CodingPage(QWidget):
    def __init__(self, runtime, use_chat):
        super().__init__()
        self.runtime = runtime
        self.use_chat = use_chat
        self.root = None
        self.future = None
        self.workspace_locked=False
        self.discard=False
        self.selected = None
        layout = QVBoxLayout(self)
        self.info = QLabel("Select a project to inspect its source locally. No files are modified or executed.")
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.info)
        self.open = QPushButton("Open project")
        self.open.clicked.connect(self.select_project)
        row=QHBoxLayout()
        row.addWidget(self.open)
        self.create=QPushButton("Create Python project")
        self.create.clicked.connect(self.create_project)
        row.addWidget(self.create)
        layout.addLayout(row)
        self.files = QListWidget()
        self.files.setAccessibleName("Project source files")
        self.files.currentItemChanged.connect(self.select_file)
        layout.addWidget(self.files)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setAccessibleName("Source preview")
        layout.addWidget(self.preview, 1)
        self.task=QComboBox()
        self.task.addItems([name for name in TASKS if name!="Generate new code"])
        self.task.setAccessibleName("Selected source AI task")
        self.review = QPushButton("Prepare task in local AI Chat")
        self.review.clicked.connect(self.prepare_review)
        self.review.setEnabled(False)
        tasks=QHBoxLayout()
        tasks.addWidget(self.task,1)
        tasks.addWidget(self.review)
        layout.addLayout(tasks)
        self.generate=QPushButton("Draft new code with local AI")
        self.generate.clicked.connect(self.prepare_generation)
        layout.addWidget(self.generate)
        self.syntax=QPushButton("Check selected Python syntax and structure")
        self.syntax.setEnabled(False)
        self.syntax.clicked.connect(self.check_syntax)
        tools=QHBoxLayout()
        tools.addWidget(self.syntax)
        self.tests=QPushButton("Run trusted project tests")
        self.tests.clicked.connect(self.open_tests)
        self.tests.setEnabled(False)
        tools.addWidget(self.tests)
        layout.addLayout(tools)
        self.analysis=QPushButton("Static project overview")
        self.analysis.clicked.connect(self.open_analysis)
        self.analysis.setEnabled(False)
        layout.addWidget(self.analysis)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.setInterval(150)

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.discard=True
            self.root=self.selected=None
            self.files.clear()
            self.preview.clear()
            if self.future is not None:self.future.cancel()
            for button in (self.tests,self.analysis,self.review,self.syntax):button.setEnabled(False)
            self.info.setText("Source preview cleared for privacy lock. Select project again after unlocking.")
        self.open.setEnabled(not locked and self.future is None)
        self.create.setEnabled(not locked and self.future is None)
        self.generate.setEnabled(not locked)

    def open_analysis(self):
        if self.workspace_locked or not self.root or self.future is not None:return
        from .project_analysis_ui import ProjectAnalysisDialog
        dialog=ProjectAnalysisDialog(self.runtime,self.root,self)
        dialog.exec()
        dialog.deleteLater()

    def open_tests(self):
        if self.workspace_locked or not self.root or self.future is not None:return
        from .test_runner_ui import ProjectTestsDialog
        dialog=ProjectTestsDialog(self.runtime,self.root,self)
        dialog.exec()
        dialog.deleteLater()

    def create_project(self):
        if self.workspace_locked or self.future is not None:return
        from .project_scaffold import preview_project,create_project
        parent=QFileDialog.getExistingDirectory(self,"Choose parent folder for new project")
        if not parent:return
        name,ok=QInputDialog.getText(self,"New Python project","Project folder name:")
        if not ok:return
        try:target,files=preview_project(parent,name)
        except (ValueError,OSError) as exc:
            self.info.setText(f"Cannot create project: {exc}")
            return
        box=QMessageBox(self)
        box.setWindowTitle("Approve new project creation")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f"Create new folder {target} and these four starter files?\n\n"+"\n".join(files)+"\n\nNo existing files will be overwritten. Nothing will be executed, installed or pushed.")
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec()!=QMessageBox.StandardButton.Yes or self.workspace_locked:return
        try:created=create_project(parent,name,approved=True)
        except (ValueError,OSError) as exc:
            self.info.setText(f"Project creation did not complete. Inspect any newly created folder; nothing was deleted. {exc}")
            return
        self.inspect_project(str(created))

    def select_project(self):
        if self.workspace_locked or self.future is not None:return
        directory=QFileDialog.getExistingDirectory(self,"Select approved project folder")
        if directory:self.inspect_project(directory)

    def inspect_project(self,directory):
        if self.workspace_locked or self.future is not None:return
        self.discard=False
        self.root=directory
        self.files.clear()
        self.preview.clear()
        self.selected=None
        self.review.setEnabled(False)
        self.syntax.setEnabled(False)
        self.open.setEnabled(False)
        self.create.setEnabled(False)
        self.tests.setEnabled(False)
        self.analysis.setEnabled(False)
        self.info.setText("Inspecting selected project…")
        self.future=self.runtime.tasks.submit(inventory,directory)
        self.timer.start()

    def poll(self):
        if self.future is not None and self.future.done():
            if self.discard or self.workspace_locked:
                self.future=None
                self.timer.stop()
                self.open.setEnabled(not self.workspace_locked)
                self.create.setEnabled(not self.workspace_locked)
                self.info.setText("Pending project preview discarded.")
                return
            try:
                files = self.future.result()
                self.files.clear()
                self.preview.clear()
                self.review.setEnabled(False)
                self.syntax.setEnabled(False)
                for file in files:
                    item = QListWidgetItem(f"{file.relative_path} · {file.language}")
                    item.setData(Qt.ItemDataRole.UserRole, file.relative_path)
                    self.files.addItem(item)
                self.tests.setEnabled(True)
                self.analysis.setEnabled(True)
                self.info.setText(f"{len(files)} eligible source files (up to 1,500 results / 25,000 paths scanned).")
            except Exception:
                self.info.setText("Project could not be inspected.")
            self.future = None
            self.timer.stop()
            self.open.setEnabled(not self.workspace_locked)
            self.create.setEnabled(not self.workspace_locked)

    def select_file(self, item, previous=None):
        if self.workspace_locked or item is None:
            self.review.setEnabled(False)
            self.syntax.setEnabled(False)
            self.selected=None
            return
        self.selected = item.data(Qt.ItemDataRole.UserRole)
        try:
            content = read_source(self.root, self.selected)
            self.preview.setPlainText(content)
            self.review.setEnabled(True)
            self.syntax.setEnabled(Path(self.selected).suffix.casefold()==".py")
        except Exception:
            self.preview.setPlainText("Source unavailable or too large for preview.")
            self.review.setEnabled(False)
            self.syntax.setEnabled(False)

    def check_syntax(self):
        if not self.workspace_locked and self.selected and self.syntax.isEnabled():
            try:
                self.info.setText(python_analysis(self.preview.toPlainText()))
            except ValueError as exc:
                self.info.setText(str(exc))

    def prepare_generation(self):
        if self.workspace_locked:return
        requirements,ok=QInputDialog.getMultiLineText(self,"Draft new code","Describe the code and constraints (up to 1,500 characters):")
        if not ok:return
        self.prepare_task("Generate new code",requirements)

    def prepare_review(self):
        if self.workspace_locked or not self.selected or not self.review.isEnabled():return
        task=self.task.currentText()
        requirements,ok=QInputDialog.getMultiLineText(self,task,"Optional requirements or diagnostic details (up to 1,500 characters):")
        if not ok:return
        self.prepare_task(task,requirements,self.selected,self.preview.toPlainText())

    def prepare_task(self,task,requirements,relative_path=None,source=None):
        if self.workspace_locked:return
        try:prompt=prepare_coding_task(task,requirements,relative_path,source)
        except ValueError as exc:
            self.info.setText(str(exc))
            return
        if self.use_chat(prompt) is not False:
            self.info.setText("Local AI draft prepared for review. Nothing was sent or executed.")
        else:
            self.info.setText("Existing local AI draft or active response retained.")
