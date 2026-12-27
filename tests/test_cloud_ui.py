import os,time
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant import cloud_ui
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config

class Vault:
    def get(self,key):
        return "fixture-key"

class Provider:
    calls=[]
    def __init__(self,key,model):
        self.model=model
    def stream(self,prompt,approved,cancel):
        self.calls.append((prompt,approved))
        yield "Approved response"

def test_cloud_requires_confirmation(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    monkeypatch.setattr(cloud_ui,"Credentials",Vault)
    monkeypatch.setattr(cloud_ui,"OpenAIProvider",Provider)
    page=cloud_ui.CloudPage(runtime)
    Provider.calls.clear()
    try:
        page.model.setText("fixture")
        page.prompt.setPlainText("Only this text")
        page.submit()
        assert not Provider.calls and not page.busy
        runtime.config.set_external_allowed(True)
        page.prompt.setPlainText("Only this text")
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.No)
        page.submit()
        assert not Provider.calls and not page.busy
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        page.submit()
        deadline=time.monotonic()+3
        while page.busy and time.monotonic()<deadline:
            app.processEvents()
            page.poll()
            time.sleep(.01)
        assert Provider.calls==[("Only this text",True)]
        assert page.output.toPlainText()=="Approved response"
    finally:
        page.close()
        runtime.close()

def test_claude_provider_key_isolation_and_refusal(tmp_path,monkeypatch):
    from argus_assistant.anthropic_cloud import CloudRefusal
    class IsolatedVault:
        keys={}
        reads=[]
        def get(self,key):
            self.reads.append(key)
            return self.keys.get(key)
        def store(self,key,value):self.keys[key]=value
        def delete(self,key):self.keys.pop(key,None)
    class ClaudeFixture:
        calls=[]
        def __init__(self,key,model):
            if not key:raise ValueError("Missing key")
            self.key,self.model=key,model
        def stream(self,prompt,approved,cancel):
            self.calls.append((self.key,prompt,approved))
            yield "Discard partial text"
            raise CloudRefusal("fixture refusal")
    runtime=Runtime.start(Config(tmp_path))
    monkeypatch.setattr(cloud_ui,"Credentials",IsolatedVault)
    monkeypatch.setattr(cloud_ui,"OpenAIProvider",Provider)
    monkeypatch.setattr(cloud_ui,"AnthropicProvider",ClaudeFixture)
    page=cloud_ui.CloudPage(runtime)
    try:
        page.key.setText("openai-key");page.save_key()
        page.provider_choice.setCurrentIndex(1)
        assert not page.key.text()
        page.key.setText("claude-key");page.save_key()
        assert IsolatedVault.keys=={page.KEY:"openai-key",page.CLAUDE_KEY:"claude-key"}
        page.model.setText("fixture")
        page.prompt.setPlainText("Only this prompt")
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.No)
        page.submit()
        assert not IsolatedVault.reads and not ClaudeFixture.calls
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        page.submit()
        deadline=time.monotonic()+3
        while page.busy and time.monotonic()<deadline:
            page.poll()
            time.sleep(.01)
        assert ClaudeFixture.calls==[("claude-key","Only this prompt",True)]
        assert IsolatedVault.reads==[page.CLAUDE_KEY]
        assert not page.output.toPlainText()
        assert "declined" in page.status.text()
        page.remove_key()
        assert IsolatedVault.keys=={page.KEY:"openai-key"}
    finally:
        page.close()
        runtime.close()
