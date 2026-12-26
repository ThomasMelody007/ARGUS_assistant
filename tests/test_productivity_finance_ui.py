import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from argus_assistant.runtime import Runtime
from argus_assistant.config import Config
from argus_assistant.habits import Habits
from argus_assistant.habits_ui import HabitsPage
from argus_assistant.timetable import Timetable
from argus_assistant.timetable_ui import TimetablePage
from argus_assistant.finance import Ledger
from argus_assistant.budget_ui import BudgetPage
from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_ui import PortfolioTrackingPage

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

def test_daily_habit_ui_roundtrip(tmp_path):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    page=HabitsPage(runtime)
    page.habits=Habits(tmp_path/"habits.db",Vault())
    try:
        page.name.setText("Reading")
        page.add()
        assert page.rows.count()==1
        page.rows.setCurrentRow(0)
        page.toggle()
        assert "Done" in page.rows.item(0).text()
    finally:
        page.close()
        runtime.close()

def test_weekly_timetable_ui_roundtrip(tmp_path):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    page=TimetablePage(runtime)
    page.table=Timetable(tmp_path/"timetable.db",Vault())
    try:
        page.title.setText("Lecture")
        page.location.setText("Room A")
        page.add()
        assert page.rows.count()==1
        assert "Monday" in page.rows.item(0).text() and "Room A" in page.rows.item(0).text()
    finally:
        page.close()
        runtime.close()

def test_budget_goal_ui_roundtrip(tmp_path):
    app=QApplication.instance() or QApplication([])
    ledger=Ledger(tmp_path/"finance.db",Vault())
    page=BudgetPage(lambda:ledger)
    try:
        page.month.setText("2026-12")
        page.category.setText("Food")
        page.limit.setText("50")
        page.set_budget()
        assert "50" in page.output.toPlainText()
        page.goal_name.setText("Trip")
        page.target.setText("100")
        page.saved.setText("25")
        page.add_goal()
        assert "75.00 remaining" in page.output.toPlainText()
    finally:
        page.close()

def test_portfolio_tracking_ui_roundtrip(tmp_path):
    app=QApplication.instance() or QApplication([])
    portfolio=Portfolio(tmp_path/"investments.db",Vault())
    portfolio.add("EXAMPLE","Stock","GBP","2","5","10")
    page=PortfolioTrackingPage(lambda:portfolio)
    try:
        page.symbol.setText("EXAMPLE")
        page.watch()
        page.amount.setText("2")
        page.dividend()
        assert page.records.count()==2
        assert "100.0%" in page.allocation.toPlainText()
    finally:
        page.close()
