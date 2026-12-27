"""A compact scatter plot of actual saved valuation observations."""
from decimal import Decimal
from PySide6.QtCore import QPointF,Qt
from PySide6.QtGui import QPainter,QPen
from PySide6.QtWidgets import QWidget


class ValuationChart(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.points=[]
        self.currency=""
        self.setMinimumHeight(190)
        self.setAccessibleName("Recorded portfolio valuation observations")

    def set_points(self,currency,points):
        self.currency=currency
        self.points=list(points)
        self.setAccessibleDescription(f"{len(self.points)} recorded {currency} observations. Values are not returns.")
        self.update()

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fg=self.palette().windowText().color()
        accent=self.palette().highlight().color()
        painter.setPen(fg)
        if not self.points:
            painter.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"No priced valuation snapshots")
            return
        left,right=12,max(13,self.width()-12)
        top,bottom=40,max(41,self.height()-45)
        times=[p[0].timestamp() for p in self.points]
        values=[p[1] for p in self.points]
        low,high=min(values),max(values)
        xmin,xmax=min(times),max(times)
        painter.drawText(left,18,f"{self.currency} · {len(values)} recorded observations")
        painter.drawText(left,35,f"Range: {low:,.2f} – {high:,.2f}")
        painter.drawLine(left,bottom,right,bottom)
        painter.setPen(QPen(accent,5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        for timestamp,value in zip(times,values):
            x=(timestamp-xmin)/(xmax-xmin) if xmax!=xmin else .5
            y=float((value-low)/(high-low)) if high!=low else float(Decimal(".5"))
            painter.drawPoint(QPointF(left+x*(right-left),bottom-y*(bottom-top)))
        painter.setPen(fg)
        first=self.points[0][0].strftime("%d %b %Y")
        last=self.points[-1][0].strftime("%d %b %Y")
        painter.drawText(left,bottom+20,first)
        if first!=last:
            painter.drawText(max(left,right-painter.fontMetrics().horizontalAdvance(last)),bottom+20,last)
        painter.drawText(left,bottom+38,"UTC · range-scaled values · points only")
