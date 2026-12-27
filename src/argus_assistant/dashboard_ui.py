"""Original local telemetry visuals; never synthesize sample values."""
from collections import deque
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QLinearGradient
from PySide6.QtWidgets import QWidget, QSizePolicy


class TelemetryStrip(QWidget):
    """Recent measured CPU/RAM samples, fixed 0–100% scale; gaps reset series."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.samples=deque(maxlen=60)
        self.setMinimumHeight(62)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.setAccessibleName("Recent measured CPU and memory utilisation, 0 to 100 percent")
        self.setAccessibleDescription("No samples yet.")

    def add_sample(self,cpu,memory):
        if not all(isinstance(v,(int,float)) and 0<=v<=100 for v in (cpu,memory)):
            self.clear_samples()
            return
        self.samples.append((cpu,memory))
        self.setAccessibleDescription(f"Latest CPU {cpu:.0f}%, memory {memory:.0f}%.")
        self.update()

    def clear_samples(self):
        self.samples.clear()
        self.setAccessibleDescription("No current telemetry available.")
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(7,5,max(1,self.width()-14),max(1,self.height()-10))
        p.setPen(QPen(QColor("#65758d"),0.6,Qt.PenStyle.DotLine))
        for level in (0,50,100):
            y=rect.bottom()-rect.height()*level/100
            p.drawLine(QPointF(rect.left(),y),QPointF(rect.right(),y))
        for series,color in ((0,"#2bb9a6"),(1,"#8c88f4")):
            p.setPen(QPen(QColor(color),2))
            path=QPainterPath()
            for i,sample in enumerate(self.samples):
                x=rect.right()-(len(self.samples)-1-i)*rect.width()/59
                y=rect.bottom()-sample[series]*rect.height()/100
                if i==0:path.moveTo(x,y)
                else:path.lineTo(x,y)
            if len(self.samples)==1:
                p.drawEllipse(path.currentPosition(),2,2)
            elif self.samples:p.drawPath(path)
        p.end()


class Horizon(QWidget):
    """A brand illustration, explicitly decorative; no simulated live data."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setMinimumSize(112,104)
        self.setMaximumWidth(170)
        self.setAccessibleName("ARGUS brand illustration")

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height()
        center=QPointF(w*.53,h*.54)
        radius=min(w,h)*.39
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(4,0,-1):
            p.setBrush(QColor(89,102,219,15+i*3))
            p.drawEllipse(center,radius+i*5,radius+i*5)
        grad=QLinearGradient(center.x()-radius,center.y()-radius,
                             center.x()+radius,center.y()+radius)
        grad.setColorAt(0,QColor("#96a4ff"))
        grad.setColorAt(.45,QColor("#4a5bba"))
        grad.setColorAt(1,QColor("#162039"))
        p.setBrush(grad)
        p.drawEllipse(center,radius,radius)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#7ee5dc"),1.4))
        p.drawArc(QRectF(center.x()-radius-5,center.y()-radius-5,
                         (radius+5)*2,(radius+5)*2),25*16,120*16)
        p.setPen(QPen(QColor("#b7c4fc"),.9))
        p.drawArc(QRectF(center.x()-radius-11,center.y()-radius-11,
                         (radius+11)*2,(radius+11)*2),200*16,85*16)
        p.end()
