from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QInputDialog
from .file_management import copy_file,create_folder,move_file,rename_file


class FileManagementPage(QWidget):
    def __init__(self,runtime):
        super().__init__()
        self.runtime=runtime
        self.future=None
        layout=QVBoxLayout(self)
        self.status=QLabel('Approved local file actions only. Existing files are never overwritten. Move and rename change the original path; no deletion action is offered.')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.copy=QPushButton('Copy a selected file to a folder')
        self.copy.clicked.connect(self.start_copy)
        layout.addWidget(self.copy)
        self.folder=QPushButton('Create a new folder')
        self.folder.clicked.connect(self.start_folder)
        layout.addWidget(self.folder)
        self.move=QPushButton('Move a selected file (same volume)')
        self.move.clicked.connect(self.start_move)
        layout.addWidget(self.move)
        self.rename=QPushButton('Rename a selected file')
        self.rename.clicked.connect(self.start_rename)
        layout.addWidget(self.rename)
        layout.addStretch(1)
        self.timer=QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.poll)

    def start_copy(self):
        if self.future is not None: return
        source,_=QFileDialog.getOpenFileName(self,'Select source file')
        if not source: return
        folder=QFileDialog.getExistingDirectory(self,'Select destination folder')
        if not folder: return
        # Use plain-text dialog, never interpret user-selected paths as markup.
        self.confirm_and_start('Copy selected file',f'Source: {source}\nDestination folder: {folder}\n\nExisting files will not be overwritten.',copy_file,source,folder)

    def start_folder(self):
        if self.future is not None: return
        parent=QFileDialog.getExistingDirectory(self,'Select parent folder')
        if not parent: return
        name,ok=QInputDialog.getText(self,'New folder','Folder name')
        if ok:
            self.confirm_and_start('Create new folder',f'Parent: {parent}\nName: {name}\n\nExisting folders will not be overwritten.',create_folder,parent,name)

    def start_move(self):
        if self.future is not None: return
        source,_=QFileDialog.getOpenFileName(self,'Select file to move')
        if not source: return
        folder=QFileDialog.getExistingDirectory(self,'Select destination folder')
        if not folder: return
        self.confirm_and_start('Move selected file',f'Source: {source}\nDestination folder: {folder}\n\nThe file will no longer be at its original path. Existing files will not be overwritten.',move_file,source,folder)

    def start_rename(self):
        if self.future is not None: return
        source,_=QFileDialog.getOpenFileName(self,'Select file to rename')
        if not source: return
        name,ok=QInputDialog.getText(self,'Rename selected file','New filename (including extension)')
        if ok:
            self.confirm_and_start('Rename selected file',f'Source: {source}\nNew filename: {name}\n\nThe original path will change. Existing files will not be overwritten.',rename_file,source,name)

    def confirm_and_start(self,title,description,action,*args):
        box=QMessageBox(self)
        box.setWindowTitle(title)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(description)
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec()!=QMessageBox.StandardButton.Yes: return
        self.copy.setEnabled(False)
        self.folder.setEnabled(False)
        self.move.setEnabled(False)
        self.rename.setEnabled(False)
        self.status.setText('Running approved file action…')
        self.future=self.runtime.tasks.submit(action,*args,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done(): return
        try:
            self.status.setText(f'Completed: {self.future.result()}')
        except FileExistsError:
            self.status.setText('Destination already exists. Nothing overwritten.')
        except Exception:
            self.status.setText('Action failed. Check path, permissions, file size and available storage.')
        self.future=None
        self.timer.stop()
        self.copy.setEnabled(True)
        self.folder.setEnabled(True)
        self.move.setEnabled(True)
        self.rename.setEnabled(True)
