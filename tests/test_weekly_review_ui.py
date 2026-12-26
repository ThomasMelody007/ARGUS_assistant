import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from datetime import datetime
from PySide6.QtWidgets import QApplication
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.storage import get_setting
from argus_assistant.goals import Goals
from argus_assistant import weekly_review_ui
from test_goals import Vault


class Sunday(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026,12,27,19).astimezone()


def test_opt_in_weekly_review_runs_once(tmp_path, monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    vault=Vault()
    monkeypatch.setattr(weekly_review_ui,'Credentials',lambda:vault)
    monkeypatch.setattr(weekly_review_ui,'datetime',Sunday)
    Goals(tmp_path/'goals.db',vault).save('Personal project',progress=40)
    page=weekly_review_ui.WeeklyReviewPage(runtime)
    try:
        page.poll()
        assert page.future is None
        page.enabled.setChecked(True)
        page.poll()
        assert page.future is not None
        page.future.result(timeout=5)
        page.poll()
        assert 'Personal project: 40%' in page.output.toPlainText()
        assert page.future is None
        assert get_setting(runtime.config.database,'weekly_review_last')=='2026-W52'
        page.poll()
        assert page.future is None
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
