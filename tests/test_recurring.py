import unittest
from argus_assistant.recurring import potential_recurring

class RecurringTests(unittest.TestCase):
    def test_only_regular_monthly_outflows_same_account(self):
        def row(day,amount,account="a",name="Service"):
            return {"date":day,"amount":amount,"account":account,"name":name}
        rows=[row("2026-10-31","-10"),row("2026-11-30","-10"),row("2026-12-31","-10"),
              row("2026-10-31","-99","b"),row("2026-11-30","-99","b"),
              row("2026-12-31","999","b")]
        result=potential_recurring(rows,[{"id":"a","currency":"GBP"},{"id":"b","currency":"USD"}])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["next_estimate"],"2027-01-31")
        self.assertEqual(result[0]["currency"],"GBP")
        rows.append(row("2027-01-01","-50"))
        self.assertEqual(potential_recurring(rows,[{"id":"a","currency":"GBP"}]),[])
