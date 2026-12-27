from PySide6.QtWidgets import QDialog,QWidget,QVBoxLayout,QLabel,QComboBox,QPushButton,QFileDialog,QPlainTextEdit,QHBoxLayout,QMessageBox
from .integrations import PRODUCTS,load_snapshot,SnapshotArchive,describe,prepare_snapshot_context
from .security import Credentials

class IntegrationsPage(QWidget):
    def __init__(self,runtime=None,context_callback=None):
        super().__init__()
        self.runtime=runtime
        self.context_callback=context_callback
        self.pending=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Partner intelligence · local imports only. No live applications connected.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.apps=QComboBox()
        self.apps.addItems(sorted(PRODUCTS))
        layout.addWidget(self.apps)
        self.apps.currentTextChanged.connect(self.clear_preview)
        button=QPushButton("Import local snapshot")
        button.clicked.connect(self.select)
        layout.addWidget(button)
        if runtime is not None:
            connect=QPushButton("Connect to signed local partner adapter")
            connect.clicked.connect(self.connect_partner)
            layout.addWidget(connect)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        row=QHBoxLayout()
        for label,callback in (("Retain / replace latest",self.save),("View saved dashboard",self.refresh),("Remove selected partner",self.remove),("Prepare local AI draft",self.draft)):
            button=QPushButton(label)
            button.clicked.connect(callback)
            button.setEnabled(runtime is not None)
            row.addWidget(button)
        layout.addLayout(row)
        self.dashboard=QPlainTextEdit()
        self.dashboard.setReadOnly(True)
        self.dashboard.setPlaceholderText("Saved overview is encrypted. Select View saved dashboard to open it.")
        layout.addWidget(self.dashboard,2)

    def connect_partner(self):
        from .partner_protocol_ui import PartnerConnectionDialog
        dialog=PartnerConnectionDialog(self.runtime,self.apps.currentText(),self)
        try:
            if dialog.exec()==QDialog.DialogCode.Accepted and dialog.snapshot is not None:
                self.pending=dialog.snapshot
                self.output.setPlainText(describe(self.pending))
                self.status.setText("Authenticated local preview only · nothing retained.")
        finally:dialog.deleteLater()

    def archive(self):
        return SnapshotArchive(self.runtime.config.root/"integrations.db",Credentials())

    def approved(self,title,body):
        return QMessageBox.question(self,title,body,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes

    def clear_preview(self,*_):
        self.pending=None
        self.output.clear()

    def select(self):
        path,_=QFileDialog.getOpenFileName(self,"Select authorised local export","","JSON (*.json)")
        if not path:return
        self.clear_preview()
        try:
            self.pending=load_snapshot(path,self.apps.currentText())
            self.output.setPlainText(describe(self.pending))
            self.status.setText("Preview only · not live · nothing retained")
        except Exception:
            self.status.setText("This export is unavailable or not compatible with the documented schema.")

    def save(self):
        if self.pending is None:
            self.status.setText("Import a snapshot first.")
            return
        if not self.approved("Retain partner snapshot","Encrypt the displayed metrics locally and replace any previous saved snapshot for this partner?"):return
        try:
            self.archive().save(self.pending,True)
            self.status.setText("Latest snapshot retained locally. Refresh to view it.")
            self.dashboard.clear()
        except Exception:self.status.setText("Could not retain the snapshot. Check its metrics or local vault.")

    def refresh(self):
        if not self.approved("Open saved dashboard","Read the latest encrypted aggregate snapshots from your local vault?"):return
        try:
            rows=self.archive().list()
            by_product={s.application:s for s in rows}
            self.dashboard.setPlainText("\n\n".join(describe(by_product[p]) if p in by_product else f"{p} · no saved import" for p in sorted(PRODUCTS)))
            self.status.setText("Saved dashboard · source unverified · not live")
        except Exception:
            self.dashboard.clear()
            self.status.setText("Encrypted dashboard unavailable.")

    def remove(self):
        product=self.apps.currentText()
        if not self.approved("Remove saved import",f"Remove the retained aggregate snapshot for {product}?"):return
        try:
            self.archive().remove(product,True)
            self.dashboard.clear()
            self.status.setText("Selected partner snapshot removed.")
        except Exception:self.status.setText("Snapshot removal failed.")

    def draft(self):
        if not self.context_callback or not self.runtime.config.memory_permission("draft"):
            self.status.setText("Saved-record draft permission is disabled in Settings.")
            return
        if not self.approved("Review local aggregate draft","Read saved partner summaries for a local AI draft? Nothing will be sent."):return
        try:
            text=prepare_snapshot_context(self.archive().list())
            if self.approved("Copy reviewed draft",text):
                self.context_callback(text)
        except Exception:self.status.setText("No saved snapshots or local vault unavailable.")
