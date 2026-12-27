from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QFileDialog,QLabel,QListWidget,QMessageBox,
                               QPlainTextEdit,QPushButton,QVBoxLayout,QHBoxLayout)
from .automation import read_skill,encode_skill,steps
from .skill_catalogue import SkillCatalogue,BUILTINS


class SkillCatalogueDialog(QDialog):
    def __init__(self,path,activate,parent=None):
        super().__init__(parent)
        self.catalogue=SkillCatalogue(path)
        self.activate=activate
        self.entries=[]
        self.setWindowTitle("ARGUS · Local skill catalogue")
        self.resize(680,520)
        layout=QVBoxLayout(self)
        self.status=QLabel("Built-in and locally saved declarative workflows. No downloads, scripts, dependencies or executable code.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.rows=QListWidget()
        self.rows.currentRowChanged.connect(self.select)
        layout.addWidget(self.rows,1)
        self.details=QPlainTextEdit()
        self.details.setReadOnly(True)
        layout.addWidget(self.details,1)
        bar=QHBoxLayout()
        for label,callback in (("Save manifest copy",self.add),("Activate selected",self.install),("Export selected",self.export),("Remove saved copy",self.remove)):
            button=QPushButton(label)
            button.clicked.connect(callback)
            bar.addWidget(button)
        layout.addLayout(bar)
        self.reload()

    def reload(self):
        try:self.entries=[(skill,False) for skill in BUILTINS]+[(skill,True) for skill in self.catalogue.list()]
        except Exception:
            self.entries=[(skill,False) for skill in BUILTINS]
            self.status.setText("Saved catalogue unavailable. Bundled workflows remain available.")
        self.rows.clear()
        for skill,saved in self.entries:self.rows.addItem(("Local · " if saved else "Bundled · ")+skill.name)
        self.rows.setCurrentRow(0)

    def selected(self):
        index=self.rows.currentRow()
        return self.entries[index] if 0<=index<len(self.entries) else (None,False)

    def select(self,index):
        if not hasattr(self,"details"):return
        skill,_=self.selected()
        self.details.setPlainText("Read-only actions in order:\n"+"\n".join(steps(skill))+"\n\n"+encode_skill(skill) if skill else "")

    def add(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose local skill manifest","","JSON (*.json)")
        if not path:return
        try:
            skill=read_skill(path)
            if QMessageBox.question(self,"Save reviewed manifest",f"Save {skill.name} with read-only actions: {', '.join(steps(skill))}? Replace a local copy with the same name if present? This does not activate or schedule it.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
            self.catalogue.save(skill,replace=True)
            self.reload()
            self.status.setText("Manifest saved locally. Activate it separately when ready.")
        except Exception:self.status.setText("Manifest rejected or catalogue unavailable.")

    def install(self):
        skill,_=self.selected()
        if skill:self.activate(skill)

    def export(self):
        skill,_=self.selected()
        if not skill:return
        path,_=QFileDialog.getSaveFileName(self,"Export declarative skill","ARGUS-skill.json","JSON (*.json)")
        if path:
            try:
                with Path(path).open("x",encoding="utf-8") as file:file.write(encode_skill(skill))
                self.status.setText("Manifest exported.")
            except OSError:self.status.setText("Choose a new writable filename.")

    def remove(self):
        skill,saved=self.selected()
        if not saved:return
        if QMessageBox.question(self,"Remove saved manifest","Remove the local catalogue copy? This does not affect an already active or scheduled workflow.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            self.catalogue.remove(skill.name,True)
            self.reload()
        except Exception:self.status.setText("Manifest removal failed.")
