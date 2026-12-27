from datetime import datetime,timezone
from PySide6.QtWidgets import QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.international_news import InternationalPreview,ArticleMetadata
from argus_assistant.international_news_ui import InternationalNewsDialog


def test_individual_news_lookup_consent_and_cached_metadata(tmp_path,monkeypatch):
    runtime=Runtime.start(Config(tmp_path))
    cache={}
    calls=[]
    class Client:
        def fetch(self,topic,approved=False):
            calls.append((topic,approved))
            stamp=datetime.now(timezone.utc).isoformat()
            return InternationalPreview(topic,stamp,(ArticleMetadata("Fixture","https://news.publisher.org/story",stamp,"news.publisher.org","UK","English"),),0)
    dialog=InternationalNewsDialog(runtime,cache,client=Client())
    try:
        runtime.config.set_external_allowed(False)
        dialog.collect()
        assert not calls
        runtime.config.set_external_allowed(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.No)
        dialog.collect()
        assert not calls
        monkeypatch.setattr(QMessageBox,"question",lambda *args:QMessageBox.StandardButton.Yes)
        dialog.collect()
        dialog.future.result(timeout=5)
        dialog.poll()
        assert calls==[("Economy and markets",True)]
        assert dialog.rows.count()==1
        assert "Economy and markets" in cache
        assert "Fixture" in dialog.rows.item(0).text()
    finally:
        dialog.close()
        runtime.close()
