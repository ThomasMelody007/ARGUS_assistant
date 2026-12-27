from datetime import datetime
from threading import Event
from PySide6.QtCore import QTimer,QTime
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QCheckBox,QTimeEdit,QFileDialog,QPlainTextEdit,QMessageBox,QDialog,QDialogButtonBox,QLineEdit
from .agents import default_registry
from .automation import Skill,Workflow,ALLOWED_ACTIONS,steps,encode_skill,read_skill,parse_skill,due,run_skill
from .storage import get_setting,set_setting,database

class SkillPage(QWidget):
    def __init__(self,runtime,changed):
        super().__init__()
        self.path=runtime.config.database
        self.changed=changed
        layout=QVBoxLayout(self)
        self.info=QLabel("Local catalogue · JSON manifests only. No executable extensions.")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        for label,callback in [("Install built-in system check",self.builtin),("Build custom workflow",self.build),("Install public intelligence review",self.intelligence),("Import / replace JSON skill",self.import_file),("Remove installed skill",self.remove)]:
            button=QPushButton(label)
            button.clicked.connect(callback)
            layout.addWidget(button)
        catalog=QPushButton("Browse local and bundled skill catalogue")
        catalog.clicked.connect(self.open_catalogue)
        layout.addWidget(catalog)
        self.refresh()

    def open_catalogue(self):
        from .skill_catalogue_ui import SkillCatalogueDialog
        dialog=SkillCatalogueDialog(self.path,self.install,self)
        dialog.exec()
        dialog.deleteLater()

    def refresh(self):
        try:
            skill=parse_skill(get_setting(self.path,"installed_skill",""))
            self.info.setText(f"Installed: {skill.name}\nActions: {', '.join(steps(skill))}\nLocal read-only access")
        except (ValueError,TypeError):
            self.info.setText("No installed skill. Only local read-only JSON manifests are supported.")

    def install(self,skill):
        actions=", ".join(steps(skill))
        if QMessageBox.question(self,"Install / replace local workflow",f"Install {skill.name}? It replaces the existing workflow, disables scheduling and may run only these read-only local actions: {actions}.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            with database(self.path) as db:
                db.executemany("INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",[
                    ("automation_enabled","false"),("installed_skill",encode_skill(skill)),("automation_last_date","")])
            self.refresh()
            self.changed()

    def builtin(self):
        self.install(Skill("Daily system check","System monitoring"))

    def intelligence(self):
        self.install(Workflow("Stored intelligence review",("Cached global intelligence","Defensive cyber catalog")))

    def build(self):
        dialog=QDialog(self)
        dialog.setWindowTitle("Build a local workflow")
        layout=QVBoxLayout(dialog)
        name=QLineEdit()
        name.setPlaceholderText("Workflow name")
        layout.addWidget(name)
        layout.addWidget(QLabel("Select read-only actions in the displayed execution order. No live requests."))
        choices={}
        for action in sorted(ALLOWED_ACTIONS):
            box=QCheckBox(action)
            choices[action]=box
            layout.addWidget(box)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        try:
            skill=Workflow(name.text().strip(),tuple(action for action,box in choices.items() if box.isChecked()))
        except ValueError:
            self.info.setText("Enter a valid name and choose at least one action.")
            return
        self.install(skill)

    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Select declarative skill","","JSON (*.json)")
        if path:
            try:
                skill=read_skill(path)
            except (OSError,ValueError,TypeError):
                self.info.setText("Manifest rejected: unsupported format or action.")
                return
            self.install(skill)

    def remove(self):
        with database(self.path) as db:
            db.executemany("INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",[("automation_enabled","false"),("installed_skill","")])
        self.refresh()
        self.changed()

class AutomationPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.workspace_locked=False
        self.path=runtime.config.database
        self.registry=default_registry(runtime)
        self.future=None
        self.cancel=Event()
        layout=QVBoxLayout(self)
        self.info=QLabel()
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.enabled=QCheckBox("Run installed read-only skill daily while ARGUS is open")
        layout.addWidget(self.enabled)
        self.time=QTimeEdit()
        self.time.setDisplayFormat("HH:mm")
        value=QTime.fromString(get_setting(self.path,"automation_time","09:00"),"HH:mm")
        self.time.setTime(value if value.isValid() else QTime(9,0))
        layout.addWidget(self.time)
        self.start_button=QPushButton("Run now")
        self.start_button.clicked.connect(self.start)
        layout.addWidget(self.start_button)
        self.stop_button=QPushButton("Cancel pending result")
        self.stop_button.clicked.connect(lambda:self.cancel.set())
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.refresh()
        self.enabled.toggled.connect(self.save)
        self.time.timeChanged.connect(self.save)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(1000)

    def refresh(self):
        try:
            self.skill=parse_skill(get_setting(self.path,"installed_skill",""))
        except (ValueError,TypeError):
            self.skill=None
        self.enabled.setEnabled(self.skill is not None)
        self.enabled.setChecked(self.skill is not None and get_setting(self.path,"automation_enabled","false")=="true")
        self.start_button.setEnabled(not self.workspace_locked and self.skill is not None and self.future is None)
        self.info.setText(f"Installed skill: {self.skill.name}. Runs on this device only." if self.skill else "Install a skill in Skills Marketplace first.")
        if self.future is not None:
            self.cancel.set()

    def save(self,*_):
        set_setting(self.path,"automation_enabled","true" if self.enabled.isChecked() and self.skill else "false")
        set_setting(self.path,"automation_time",self.time.time().toString("HH:mm"))

    def set_workspace_locked(self,locked):
        self.workspace_locked=locked
        if locked:
            self.cancel.set()
            self.output.clear()
            self.info.setText("Automation paused for privacy lock.")
        self.start_button.setEnabled(not locked and self.skill is not None and self.future is None)

    def start(self,checked=False,scheduled=False):
        if self.workspace_locked or self.future is not None or not self.skill:
            return
        self.cancel=Event()
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.info.setText("Running approved read-only local workflow…")
        if scheduled:
            set_setting(self.path,"automation_last_date",datetime.now().date().isoformat())
        self.future=self.runtime.tasks.submit(run_skill,self.skill,self.registry,self.cancel)

    def poll(self):
        if self.future is not None and self.future.done():
            try:
                result=self.future.result()
                self.output.setPlainText("" if self.cancel.is_set() else result.output)
                self.info.setText("Cancelled" if self.cancel.is_set() else f"Run {result.status} · {result.timestamp}")
            except Exception:
                self.info.setText("Automation failed.")
            self.future=None
            self.start_button.setEnabled(not self.workspace_locked and self.skill is not None)
            self.stop_button.setEnabled(False)
        if not self.workspace_locked and self.future is None and self.enabled.isChecked() and self.skill:
            now=datetime.now()
            time=self.time.time()
            if due(now,time.hour(),time.minute(),get_setting(self.path,"automation_last_date","")):
                self.start(scheduled=True)
