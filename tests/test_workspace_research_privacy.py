from concurrent.futures import Future
from types import SimpleNamespace
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.research import Passage
from argus_assistant.research_ui import ResearchPage
from argus_assistant.web_research_ui import WebResearchPage
from argus_assistant.coding_ui import CodingPage
from argus_assistant.git_status_ui import GitStatusPage


def running():
    future=Future()
    assert future.set_running_or_notify_cancel()
    return future


def test_locked_workspace_discards_late_document_semantic_web_and_code_results(tmp_path):
    runtime=Runtime.start(Config(tmp_path))
    research=ResearchPage(runtime)
    web=WebResearchPage(runtime)
    code=CodingPage(runtime,lambda _:None)
    git=GitStatusPage(runtime)
    pages=(research,web,code,git)
    try:
        research.passages=[Passage("private","line 1","private text")]
        research.results.setPlainText("private text")
        research.semantic.output.setPlainText("private embedding result")
        web.output.setPlainText("old web result")
        code.root=str(tmp_path)
        code.preview.setPlainText("private source")
        git.root=str(tmp_path)
        git.output.setPlainText("private git status")
        futures=[running() for _ in range(5)]
        for page,future in zip((*pages,research.semantic),futures):
            page.future=future
        for page in pages:page.set_workspace_locked(True)
        for page in pages:page.set_workspace_locked(False)
        futures[0].set_result(([Passage("late","line 1","late private")],0))
        futures[1].set_result(SimpleNamespace(html_body="late web",citations=1,retrieved_at="fixture"))
        futures[2].set_result([SimpleNamespace(relative_path="late.py",language="Python")])
        futures[3].set_result("late git")
        futures[4].set_result([(("late","late semantic"),.9)])
        for page in (*pages,research.semantic):page.poll()
        assert not research.passages and not research.results.toPlainText()
        assert not research.semantic.output.toPlainText()
        assert not web.output.toPlainText()
        assert code.root is None and not code.preview.toPlainText() and code.files.count()==0
        assert git.root is None and not git.output.toPlainText()
        assert research.add.isEnabled() and web.run.isEnabled() and code.open.isEnabled() and git.choose.isEnabled()
    finally:
        for page in pages:
            page.close()
        runtime.close()
