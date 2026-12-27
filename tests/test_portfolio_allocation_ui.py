from argus_assistant.investments import Portfolio
from argus_assistant.portfolio_allocation_ui import AllocationDialog
from test_goals import Vault


def test_actual_portfolio_allocation_chart(tmp_path):
    portfolio=Portfolio(tmp_path/"investments.db",Vault())
    portfolio.add("AAA","Stock","GBP","1","10","25")
    portfolio.add("BBB","ETF","GBP","1","10","75")
    portfolio.add("CCC","Fund","GBP","1","10")
    portfolio.add("DDD","Crypto","USD","1","10","0")
    dialog=AllocationDialog(portfolio)
    try:
        labels=[label.text() for label in dialog.labels]
        assert "GBP 100.00 recorded · 1 unpriced" in labels
        assert "USD 0.00 recorded · 0 unpriced" in labels
        assert "No positive recorded value; percentages unavailable." in labels
        assert [bar.value() for bar in dialog.bars]==[250,750]
        assert "GBP Stock allocation 25.0%"==dialog.bars[0].accessibleName()
    finally:
        dialog.close()
