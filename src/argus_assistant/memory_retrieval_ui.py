from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QDialogButtonBox,QLabel,QListWidget,QListWidgetItem,QPlainTextEdit,QVBoxLayout


class ContextReviewDialog(QDialog):
    def __init__(self,entries,parent=None):
        super().__init__(parent)
        self.entries=entries
        self.setWindowTitle("Review saved context")
        self.resize(620,480)
        layout=QVBoxLayout(self)
        info=QLabel("Select the excerpts to include in this local message. None are selected initially. Included text becomes part of the conversation and may be saved if you explicitly archive it.")
        info.setWordWrap(True)
        layout.addWidget(info)
        self.rows=QListWidget()
        for title,excerpt in entries:
            item=QListWidgetItem(title)
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.rows.addItem(item)
        layout.addWidget(self.rows,1)
        self.preview=QPlainTextEdit()
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview,1)
        self.rows.currentRowChanged.connect(self.show_excerpt)
        self.rows.setCurrentRow(0)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Send with checked context")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def show_excerpt(self,index):
        self.preview.setPlainText(self.entries[index][1] if 0<=index<len(self.entries) else "")

    def selected(self):
        return [entry for i,entry in enumerate(self.entries) if self.rows.item(i).checkState()==Qt.CheckState.Checked]
