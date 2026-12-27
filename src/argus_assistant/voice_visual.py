"""Original ARGUS voice status visualisation, not an audio waveform."""
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget


class VoiceCore(QWidget):
    STATES={
        "idle":("Standby","#8094b8"),
        "recognition":("Recognition operation","#35d8c7"),
        "speaking":("Speech output","#9593ff"),
        "thinking":("Local AI processing","#e8b85a"),
        "stopping":("Stopping operation","#e8b85a"),
        "locked":("Workspace locked","#8094b8"),
    }
    def __init__(self,parent=None):
        super().__init__(parent)
        self.phase="idle"
        self.rotation=0
        self.setMinimumHeight(156)
        self.setMaximumHeight(176)
        self.setAccessibleName("ARGUS voice activity")
        self.setAccessibleDescription("Standby. Activity illustration, not microphone volume.")
        self.timer=QTimer(self)
        self.timer.setInterval(80)
        self.timer.timeout.connect(self.advance)

    def set_phase(self,phase):
        if phase not in self.STATES:raise ValueError("Unknown voice phase")
        if phase!=self.phase:
            self.phase=phase
            self.setAccessibleDescription(self.STATES[phase][0]+". Activity illustration, not microphone volume.")
            self.update()
        self.sync_timer()

    def sync_timer(self):
        if self.isVisible() and self.phase not in ("idle","locked"):
            if not self.timer.isActive():self.timer.start()
        else:self.timer.stop()

    def showEvent(self,event):
        super().showEvent(event)
        self.sync_timer()

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)

    def advance(self):
        self.rotation=(self.rotation+5)%360
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        caption,color=self.STATES[self.phase]
        accent=QColor(color)
        r=min(58,(self.height()-30)/2)
        x,y=self.width()/2,r+6
        center=QPointF(x,y)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#667892"),1))
        for radius in (r,r*.79,r*.56):
            p.drawEllipse(center,radius,radius)
        p.setPen(QPen(accent,3,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        for offset,length in ((0,58),(115,33),(220,75)):
            p.drawArc(QRectF(x-r,y-r,2*r,2*r),int((self.rotation+offset)*16),length*16)
        p.setPen(QPen(accent,1.8))
        p.drawPolygon(QPolygonF([QPointF(x,y-r*.43),QPointF(x+r*.36,y),
                                 QPointF(x,y+r*.43),QPointF(x-r*.36,y)]))
        p.setPen(self.palette().windowText().color())
        p.drawText(QRectF(0,y-12,self.width(),24),Qt.AlignmentFlag.AlignCenter,"A")
        p.drawText(QRectF(0,y+r+5,self.width(),22),Qt.AlignmentFlag.AlignCenter,caption)
        p.end()
