import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.memory_ui import MemoryPage
from argus_assistant.memory import MemoryStore

class Vault:
    def __init__(self):
        self.values = {}
    def get(self, key):
        return self.values.get(key)
    def store(self, key, value):
        self.values[key] = value

def test_memory_page(tmp_path):
    app = QApplication.instance() or QApplication([])
    store = MemoryStore(tmp_path / "memory.db", Vault())
    page = MemoryPage(None, store)
    try:
        page.title.setText("Test")
        page.content.setPlainText("Secret")
        page.save()
        assert page.items.count() == 1
        page.items.setCurrentRow(0)
        assert page.content.toPlainText() == "Secret"
        page.new()
        assert page.current_id is None
        page.query.setText("missing")
        page.refresh()
        assert page.items.count() == 0
    finally:
        page.close()
