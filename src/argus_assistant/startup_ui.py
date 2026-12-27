"""Branded truthful startup status; no artificial delay or fake progress."""
from pathlib import Path
from PySide6.QtCore import Qt,QRect
from PySide6.QtGui import QColor,QFont,QPainter,QPixmap
from PySide6.QtWidgets import QApplication,QSplashScreen


def startup_splash():
    pixmap=QPixmap(530,320)
    pixmap.fill(QColor("#101c2c"))
    painter=QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.fillRect(0,0,530,5,QColor("#51d5df"))
    icon=QPixmap(str(Path(__file__).with_name("assets")/"argus-icon.png"))
    if not icon.isNull():
        painter.drawPixmap(32,45,icon.scaled(88,88,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    painter.setPen(QColor("#eff5fa"))
    painter.setFont(QFont("Segoe UI",24,QFont.Weight.Bold))
    painter.drawText(QRect(136,47,360,45),Qt.AlignmentFlag.AlignVCenter,"ARGUS")
    painter.setFont(QFont("Segoe UI",12))
    painter.setPen(QColor("#9fb4c8"))
    painter.drawText(QRect(138,91,350,30),Qt.AlignmentFlag.AlignVCenter,"ASSISTANT")
    painter.setFont(QFont("Segoe UI",13))
    painter.drawText(QRect(34,151,465,35),Qt.AlignmentFlag.AlignVCenter,"Your personal intelligence system")
    painter.end()
    splash=QSplashScreen(pixmap)
    splash.setAccessibleName("ARGUS startup")
    return splash


def startup_status(splash,message):
    if splash is not None:
        splash.showMessage(message,Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignHCenter,QColor("#d8e5f0"))
        QApplication.processEvents()
