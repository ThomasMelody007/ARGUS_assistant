import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPoint
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.ui import MainWindow, SECTIONS

def test_navigation_and_theme(tmp_path):
    app = QApplication.instance() or QApplication([])
    runtime = Runtime.start(Config(tmp_path))
    window = MainWindow(runtime)
    try:
        window.show()
        app.processEvents()
        assert window.nav.count() == len(SECTIONS)
        window.nav.setCurrentRow(len(SECTIONS)-1)
        assert window.stack.currentIndex() == len(SECTIONS)-1
        window.theme.setCurrentText("light")
        assert runtime.config.theme() == "light"
        assert "#f2f5f7" in window.styleSheet()
        window.set_card_visibility("ai", False)
        assert not runtime.config.dashboard_card("ai")
        window.show_quick()
        assert window._quick.isVisible()
        window.open_section("Dashboard")
        assert window.stack.currentIndex() == 0
        assert not window._quick.isVisible()
        window.resize(1280,800)
        app.processEvents()
        assert window._dashboard_columns==4
        window.open_section("AI Chat")
        app.processEvents()
        send=window.chat_page.send
        assert send.isVisible()
        viewport=window.stack.currentWidget().viewport()
        assert send.mapTo(viewport,QPoint(0,0)).y()+send.height() <= viewport.height()
        window.resize(950,650)
        app.processEvents()
        assert window._dashboard_columns==2
        assert send.mapTo(viewport,QPoint(0,0)).y()+send.height() <= viewport.height()
        window.chat_page.prompt.setPlainText("Existing unsent question")
        assert window.use_voice_text("New draft") is False
        assert window.chat_page.prompt.toPlainText()=="Existing unsent question"
        window.chat_page.prompt.clear()
        assert window.use_voice_text("New draft") is True
        assert window.chat_page.prompt.toPlainText()=="New draft"
        assert not window.chat_page.history
        window.chat_page.busy=True
        try:
            assert window.use_voice_text("Another draft") is False
            assert window.chat_page.prompt.toPlainText()=="New draft"
        finally:
            window.chat_page.busy=False
    finally:
        window.close()
        runtime.close()

def test_session_notification_quiet_mode(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QDialog,QCheckBox,QPlainTextEdit
    runtime=Runtime.start(Config(tmp_path))
    window=MainWindow(runtime)
    try:
        window.notify("Visible fixture")
        assert window.statusBar().currentMessage()=="Visible fixture"
        def inspect_dialog(dialog):
            quiet=next(box for box in dialog.findChildren(QCheckBox) if box.text()=="Quiet mode")
            output=dialog.findChild(QPlainTextEdit)
            assert "Visible fixture" in output.toPlainText()
            assert not quiet.isChecked()
            quiet.setChecked(True)
            assert runtime.config.notification_quiet()
            assert not window.statusBar().currentMessage()
            window.notify("Quiet fixture")
            assert not window.statusBar().currentMessage()
            assert window.notifications.items()[0][1]=="Quiet fixture"
            quiet.setChecked(False)
            assert not runtime.config.notification_quiet()
            return 0
        monkeypatch.setattr(QDialog,"exec",inspect_dialog)
        window.show_notifications()
        window.notify("Visible again")
        assert window.statusBar().currentMessage()=="Visible again"
        window._locked=True
        window.statusBar().clearMessage()
        window.notify("Locked fixture")
        assert not window.statusBar().currentMessage()
        window._locked=False
    finally:
        window.close()
        runtime.close()

def test_saved_record_draft_permission_is_independent(tmp_path):
    runtime=Runtime.start(Config(tmp_path))
    window=MainWindow(runtime)
    try:
        window.memory_controls["draft"].setChecked(False)
        assert not runtime.config.memory_permission("draft")
        window.chat_page.prompt.setPlainText("Keep this draft")
        assert not window.use_saved_context("Private context")
        assert window.chat_page.prompt.toPlainText()=="Keep this draft"
        window.chat_page.prompt.clear()
        assert window.use_voice_text("Manual ordinary draft")
        window.chat_page.prompt.clear()
        window.memory_controls["draft"].setChecked(True)
        assert window.use_saved_context("Private context")
        assert window.chat_page.prompt.toPlainText()=="Private context"
        assert not window.chat_page.history
    finally:
        window.close()
        runtime.close()

def test_dashboard_telemetry_uses_only_samples(tmp_path):
    from argus_assistant.dashboard_ui import TelemetryStrip
    chart=TelemetryStrip()
    assert not chart.samples
    chart.add_sample(25,61)
    assert list(chart.samples)==[(25,61)]
    assert "CPU 25%" in chart.accessibleDescription()
    for i in range(65):chart.add_sample(i,80)
    assert len(chart.samples)==60
    chart.add_sample(float("nan"),25)
    assert not chart.samples
    chart.close()

def test_today_panel_only_loads_on_request_and_clears(tmp_path):
    from datetime import date
    from argus_assistant.dashboard_ui import TodayPanel
    runtime=Runtime.start(Config(tmp_path))
    calls=[]
    def fetch():
        calls.append(True)
        return {"day":date.today().isoformat(),"events":[("10:00","Fixture event")],"event_count":1,"due":1,"open":2,"habits_done":1,"habits_total":3}
    page=TodayPanel(runtime,fetch)
    try:
        assert calls==[]
        page.load()
        page.future.result(timeout=5)
        page.poll()
        assert "Fixture event" in page.outputs[0].text()
        page.clear()
        assert page.outputs[0].text()=="Not loaded"
    finally:
        page.timer.stop()
        page.close()
        runtime.close()


def test_local_briefing_speech_does_not_overwrite_voice_draft(tmp_path):
    from unittest.mock import Mock
    runtime=Runtime.start(Config(tmp_path))
    window=MainWindow(runtime)
    try:
        page=window.voice_page
        page.text.setPlainText("Existing voice draft")
        page.speaker=Mock()
        page.voice_list=[object()]
        assert not window.open_voice_text("New briefing")
        assert "submitted" in window.read_briefing_aloud("New briefing")
        page.speaker.say.assert_called_once_with("New briefing")
        assert page.text.toPlainText()=="Existing voice draft"
        window._locked=True
        assert "locked" in window.read_briefing_aloud("Private")
        page.speaker.say.assert_called_once()
    finally:
        window._locked=False
        window.close()
        runtime.close()
