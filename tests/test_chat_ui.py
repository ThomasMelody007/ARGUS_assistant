import os
import time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.chat_ui import ChatPage

class FixtureProvider:
    def models(self):
        return ["fixture:small"]
    def stream(self, model, messages, cancel):
        yield "Fixture "
        yield "response"

def wait_for(app, page):
    deadline = time.monotonic() + 3
    while page.busy and time.monotonic() < deadline:
        app.processEvents()
        page.poll()
        time.sleep(.01)
    assert not page.busy

def test_chat_consent_and_stream(tmp_path):
    app = QApplication.instance() or QApplication([])
    runtime = Runtime.start(Config(tmp_path))
    page = ChatPage(runtime, FixtureProvider())
    try:
        page.discover()
        wait_for(app, page)
        assert not page.send.isEnabled()
        page.consent.setChecked(True)
        assert page.send.isEnabled()
        page.prompt.setPlainText("Hello")
        page.submit()
        wait_for(app, page)
        assert "Fixture response" in page.transcript.toPlainText()
        assert len(page.history) == 2
        page.reset()
        assert not page.history
    finally:
        page.close()
        runtime.close()
