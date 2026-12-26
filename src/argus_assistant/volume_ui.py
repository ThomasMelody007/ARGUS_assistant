from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QSpinBox,QPushButton,QMessageBox
from .windows_volume import read_volume,set_volume,set_mute,VolumeUnavailable

class VolumeDialog(QDialog):
    def __init__(self,runtime,parent=None):
        super().__init__(parent)
        self.runtime=runtime
        self.future=None
        self.state=None
        self.setWindowTitle("Windows default output volume")
        self.setMinimumWidth(360)
        layout=QVBoxLayout(self)
        self.status=QLabel("Reading Windows audio output…")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.level=QSpinBox()
        self.level.setRange(0,100)
        self.level.setSuffix("%")
        self.level.setAccessibleName("Requested system volume")
        layout.addWidget(self.level)
        row=QHBoxLayout()
        self.apply=QPushButton("Apply volume")
        self.apply.clicked.connect(self.apply_level)
        row.addWidget(self.apply)
        self.mute=QPushButton("Mute")
        self.mute.clicked.connect(self.toggle_mute)
        row.addWidget(self.mute)
        layout.addLayout(row)
        self.refresh=QPushButton("Refresh output")
        self.refresh.clicked.connect(self.read)
        layout.addWidget(self.refresh)
        self.close_button=QPushButton("Close")
        self.close_button.clicked.connect(self.reject)
        layout.addWidget(self.close_button)
        self.timer=QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.poll)
        self.read()

    def buttons(self):
        idle=self.future is None
        self.level.setEnabled(idle and self.state is not None)
        self.apply.setEnabled(idle and self.state is not None)
        self.mute.setEnabled(idle and self.state is not None)
        self.refresh.setEnabled(idle)
        self.close_button.setEnabled(idle)

    def start(self,action,*args,**kwargs):
        if self.future is not None:return
        self.status.setText("Working with Windows audio…")
        self.future=self.runtime.tasks.submit(action,*args,**kwargs)
        self.buttons()
        self.timer.start()

    def read(self):
        self.start(read_volume)

    def confirm(self,text):
        box=QMessageBox(self)
        box.setWindowTitle("Confirm audio change")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec()==QMessageBox.StandardButton.Yes

    def apply_level(self):
        if self.future is not None or self.state is None:return
        value=self.level.value()
        if self.confirm(f"Set {self.state.name} to {value}% volume? Existing mute state will remain unchanged."):
            self.start(set_volume,self.state.device_id,value,approved=True)

    def toggle_mute(self):
        if self.future is not None or self.state is None:return
        muted=not self.state.muted
        if self.confirm(f"{'Mute' if muted else 'Unmute'} {self.state.name}?"):
            self.start(set_mute,self.state.device_id,muted,approved=True)

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.state=self.future.result()
            self.level.setValue(round(self.state.percent))
            self.mute.setText("Unmute" if self.state.muted else "Mute")
            self.status.setText(f"{self.state.name}\nCurrent volume {self.state.percent:.0f}% · {'Muted' if self.state.muted else 'Unmuted'}")
        except VolumeUnavailable as exc:
            self.state=None
            self.status.setText(str(exc))
        except Exception:
            self.state=None
            self.status.setText("Audio state unavailable. Refresh before trying again.")
        self.future=None
        self.timer.stop()
        self.buttons()

    def reject(self):
        if self.future is None:
            self.timer.stop()
            super().reject()

    def closeEvent(self,event):
        if self.future is not None:
            event.ignore()
        else:
            self.timer.stop()
            super().closeEvent(event)
