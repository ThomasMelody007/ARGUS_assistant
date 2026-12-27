import hashlib,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from argus_assistant.forecast import evaluate_file
from argus_assistant.forecast_history import ForecastHistory
from argus_assistant.backup import create_backup,restore_to_new_folder
from argus_assistant.memory import MemoryUnavailable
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
            backup=root/"backup.zip"
            self.assertEqual(create_backup(root,backup),1)
            self.assertEqual(restore_to_new_folder(backup,root.resolve(),"recovery",True),1)
            restored=root/"recovery"/"forecast.db"
            self.assertEqual(ForecastHistory(restored,vault).list()[0]["dataset_sha256"],report["dataset_sha256"])
            with self.assertRaises(MemoryUnavailable):
                ForecastHistory(restored,FakeVault()).list()
            with self.assertRaises(PermissionError):history.remove(record["id"])
            self.assertTrue(history.remove(record["id"],True))
            self.assertEqual(history.list(),[])

    def test_disjoint_comparable_windows_only(self):
        from argus_assistant.forecast_history import compare_prior
        start={"series_label":"example","cadence_seconds":86400,"method":"chronological-linear-return-v1","test_count":20,"input_start":"2020-01-01T00:00:00+00:00","input_end":"2020-02-01T00:00:00+00:00","dataset_sha256":"a"*64,"mae":0.01,"zero_return_mae":0.02,"observed_coverage":.9}
        end={**start,"input_start":"2020-03-01T00:00:00+00:00","input_end":"2020-04-01T00:00:00+00:00","dataset_sha256":"b"*64,"mae":0.02,"observed_coverage":.6}
        self.assertIn("Review: relative error",compare_prior(end,[start,end]))
        self.assertIn("No eligible",compare_prior({**end,"cadence_seconds":3600},[start]))
        self.assertIn("No eligible",compare_prior({**end,"input_start":"2020-01-10T00:00:00+00:00"},[start]))
