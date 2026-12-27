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

def test_opt_in_task_route_and_manual_override(tmp_path,monkeypatch):
    from argus_assistant.hardware import Hardware,GIB
    monkeypatch.setattr("argus_assistant.chat_ui.detect_hardware",lambda:Hardware("fixture",8,16*GIB,8*GIB,()))
    class RoutingProvider(FixtureProvider):
        def __init__(self):
            self.used=[]
        def catalog(self):
            return [{"name":"llama:instruct","size":3*GIB},{"name":"qwen-coder:instruct","size":2*GIB}]
        def stream(self,model,messages,cancel):
            self.used.append(model)
            yield "Fixture"
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    provider=RoutingProvider()
    page=ChatPage(runtime,provider)
    try:
        page.discover()
        wait_for(app,page)
        page.consent.setChecked(True)
        assert not page.auto_route.isChecked()
        page.models.setCurrentText("llama:instruct")
        page.auto_route.setChecked(True)
        page.prompt.setPlainText("Debug Python")
        page.submit()
        wait_for(app,page)
        assert provider.used==["qwen-coder:instruct"]
        page.auto_route.setChecked(False)
        page.prompt.setPlainText("Debug Python")
        page.submit()
        wait_for(app,page)
        assert provider.used==["qwen-coder:instruct","llama:instruct"]
    finally:
        page.close()
        runtime.close()


def test_reviewed_context_is_one_message_only(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QDialog
    from argus_assistant.memory import MemoryStore
    from argus_assistant.memory_retrieval_ui import ContextReviewDialog
    from test_semantic_index import Vault
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    vault=Vault()
    MemoryStore(tmp_path/"memory.db",vault).save("Golf routine","Golf practice on Sundays")
    monkeypatch.setattr("argus_assistant.security.Credentials",lambda:vault)
    class ContextProvider(FixtureProvider):
        def __init__(self):self.sent=[]
        def stream(self,model,messages,cancel):
            self.sent.append(messages[-1]["content"])
            yield "Fixture"
    provider=ContextProvider()
    page=ChatPage(runtime,provider)
    try:
        page.discover()
        wait_for(app,page)
        page.consent.setChecked(True)
        page.review_memory.setChecked(True)
        page.prompt.setPlainText("Golf routine?")
        monkeypatch.setattr(ContextReviewDialog,"exec",lambda self:QDialog.DialogCode.Rejected)
        page.submit()
        assert not provider.sent and page.prompt.toPlainText()=="Golf routine?"
        monkeypatch.setattr(ContextReviewDialog,"exec",lambda self:QDialog.DialogCode.Accepted)
        monkeypatch.setattr(ContextReviewDialog,"selected",lambda self:self.entries[:1])
        page.submit()
        wait_for(app,page)
        assert "Golf practice on Sundays" in provider.sent[0]
        assert not page.review_memory.isChecked()
        page.prompt.setPlainText("Next")
        page.submit()
        wait_for(app,page)
        assert provider.sent[-1]=="Next"
    finally:
        page.close()
        runtime.close()
