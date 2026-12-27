import hashlib,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from argus_assistant.forecast import evaluate_file
from argus_assistant.forecast_history import ForecastHistory
from test_preferences import FakeVault

class ForecastHistoryTests(unittest.TestCase):
    def test_actual_file_hash_opt_in_encryption_and_deletion(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            path=root/"dataset.csv"
            start=datetime(2020,1,1,tzinfo=timezone.utc)
            path.write_text("timestamp,feature,price\n"+"".join(f"{(start+timedelta(days=i)).isoformat()},{i%7},{100+i*.4}\n" for i in range(60)))
            report=evaluate_file(path)
            self.assertEqual(report["dataset_sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
            vault=FakeVault();history=ForecastHistory(root/"forecast.db",vault)
            with self.assertRaises(PermissionError):history.save(report)
            self.assertTrue(history.save(report,True))
            self.assertFalse(history.save(report,True))
            record=ForecastHistory(root/"forecast.db",vault).list()[0]
            self.assertNotIn("results",record)
            self.assertNotIn("dataset.csv",str(record))
            self.assertNotIn(report["dataset_sha256"].encode(),(root/"forecast.db").read_bytes())
            with self.assertRaises(PermissionError):history.remove(record["id"])
            self.assertTrue(history.remove(record["id"],True))
            self.assertEqual(history.list(),[])
