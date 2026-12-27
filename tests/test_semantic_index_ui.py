import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication,QMessageBox
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.memory import MemoryStore
from argus_assistant.semantic_ui import SemanticControl

class Vault:
    def __init__(self):self.values={}
    def get(self,key):return self.values.get(key)
    def store(self,key,value):self.values[key]=value

class Provider:
    def __init__(self):self.calls=[]
    def catalog(self):return [{"name":"fixture","size":1,"digest":"a"*64}]
    def embed(self,model,values):
        self.calls.append(list(values))
        return [(1.,0.) for _ in values]

def test_memory_vector_cache_opt_in_and_clear(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    store=MemoryStore(tmp_path/"memory.db",Vault());store.save("Test","Private memory")
    provider=Provider()
    monkeypatch.setattr("argus_assistant.semantic_ui.LocalEmbeddings",lambda:provider)
    control=SemanticControl(runtime,lambda:[("Test","Private memory")],memory_store=lambda:store)
    try:
        assert not control.persist.isChecked()
        control.model.setText("fixture")
        control.query.setText("Search")
        control.consent.setChecked(True)
        control.persist.setChecked(True)
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.No)
        control.start()
        assert not provider.calls
        runtime.config.set_memory_permission("embeddings",False)
        control.sources=lambda:(_ for _ in ()).throw(AssertionError("Denied sources access"))
        control.start()
        assert control.future is None and not provider.calls
        runtime.config.set_memory_permission("embeddings",True)
        control.sources=lambda:[("Test","Private memory")]
        monkeypatch.setattr(QMessageBox,"question",lambda *a:QMessageBox.StandardButton.Yes)
        for _ in range(2):
            control.start()
            control.future.result(timeout=5)
            control.poll()
            assert "Private memory" in control.output.toPlainText()
        assert len(provider.calls)==3
        control.remove_index()
        with store.session() as (db,_):
            assert db.execute("SELECT COUNT(*) FROM semantic_cache").fetchone()[0]==0
        assert len(store.list())==1
    finally:
        control.timer.stop()
        control.close()
        runtime.close()
