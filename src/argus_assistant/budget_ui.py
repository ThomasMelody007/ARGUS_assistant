from datetime import date
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QPushButton,QPlainTextEdit

class BudgetPage(QWidget):
    def __init__(self,service):
        super().__init__()
        self.service=service
        layout=QVBoxLayout(self)
        self.status=QLabel("Manual monthly budgets and savings targets. No connected bank account.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        budget=QHBoxLayout()
        self.month=QLineEdit(date.today().strftime("%Y-%m"))
        self.currency=QComboBox()
        self.currency.addItems(["GBP","USD","EUR"])
        self.category=QLineEdit()
        self.category.setPlaceholderText("Spending category")
        self.limit=QLineEdit()
        self.limit.setPlaceholderText("Monthly limit")
        for w in (self.month,self.currency,self.category,self.limit):
            budget.addWidget(w)
        save=QPushButton("Save budget")
        save.clicked.connect(self.set_budget)
        budget.addWidget(save)
        layout.addLayout(budget)
        goal=QHBoxLayout()
        self.goal_name=QLineEdit()
        self.goal_name.setPlaceholderText("Savings goal")
        self.target=QLineEdit()
        self.target.setPlaceholderText("Target amount")
        self.saved=QLineEdit("0")
        self.saved.setPlaceholderText("Amount saved")
        for w in (self.goal_name,self.target,self.saved):
            goal.addWidget(w)
        add=QPushButton("Add goal")
        add.clicked.connect(self.add_goal)
        goal.addWidget(add)
        layout.addLayout(goal)
        self.goals=QComboBox()
        layout.addWidget(self.goals)
        update=QPushButton("Update selected goal amount saved")
        update.clicked.connect(self.update_goal)
        layout.addWidget(update)
        refresh=QPushButton("Load budgets and goals")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)

    def set_budget(self):
        try:
            self.service().set_budget(self.month.text(),self.currency.currentText(),self.category.text(),self.limit.text())
            self.refresh()
        except Exception:
            self.status.setText("Budget could not be saved. Check month, category, currency and amount.")

    def add_goal(self):
        try:
            self.service().add_goal(self.goal_name.text(),self.currency.currentText(),self.target.text(),self.saved.text())
            self.refresh()
        except Exception:
            self.status.setText("Savings goal could not be saved.")

    def update_goal(self):
        try:
            self.service().update_goal(self.goals.currentData(),self.saved.text())
            self.refresh()
        except Exception:
            self.status.setText("Select a savings goal and enter a valid amount saved.")

    def refresh(self):
        try:
            ledger=self.service()
            budgets=ledger.budget_status(self.month.text())
            goals=ledger.goals()
            current=self.goals.currentData()
            self.goals.clear()
            for g in goals:
                self.goals.addItem(g["name"],g["id"])
            index=self.goals.findData(current)
            if index>=0:
                self.goals.setCurrentIndex(index)
            lines=["MONTHLY BUDGETS · recorded gross spending"]
            lines.extend(f"{b['name']} · {b['currency']} {b['spent']:,.2f} spent / {b['limit']} limit · {b['remaining']:,.2f} remaining" for b in budgets)
            lines.append("\nSAVINGS GOALS · manually recorded")
            lines.extend(f"{g['name']} · {g['currency']} {g['saved']} / {g['target']} · {g['remaining']:,.2f} remaining" for g in goals)
            self.output.setPlainText("\n".join(lines))
            self.status.setText("Local budget and goal records loaded.")
        except Exception:
            self.status.setText("Unable to load encrypted budgets or goals. Check the month.")
