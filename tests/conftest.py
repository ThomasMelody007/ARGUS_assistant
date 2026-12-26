"""Keep a single native Qt application alive throughout the desktop test run."""
import gc
import os
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session",autouse=True)
def qt_application():
    from PySide6.QtWidgets import QApplication
    app=QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    yield app


@pytest.fixture(autouse=True)
def dispose_test_windows(qt_application):
    """Dispose closed test windows and pending timers before the next test."""
    yield
    from PySide6.QtCore import QCoreApplication,QEvent,QTimer
    from shiboken6 import isValid
    for widget in qt_application.topLevelWidgets():
        if isValid(widget) and widget.parent() is None:
            for timer in widget.findChildren(QTimer):
                timer.stop()
            widget.deleteLater()
    QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
    gc.collect()
