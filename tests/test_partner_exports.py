from datetime import date
import json
import unittest
from argus_assistant.partner_exports import identity_export,performance_export

class PartnerExportTests(unittest.TestCase):
    def test_inventory_count_only(self):
        data={"schema":1,"kind":"argus-inventory-snapshot","source":"Windows","key_id":"private","entries":[{"category":"private","field":"private","token":"private","value":"private","reported":True}]}
        self.assertEqual(identity_export(data),{"inventory_entries":1})
        data["source"]="Synthetic"
        with self.assertRaises(ValueError):identity_export(data)

    def test_fitness_deduplicates_legacy_and_excludes_private_account(self):
        workout={"Date":"2026-12-26","Sport":"Running","seconds":1800,"km":5,"private":"name"}
        backup={"format":"ARGUS Performance backup","version":1,"data":{
            "argus-workouts-v1":json.dumps([workout]),
            "argus-runLogs":json.dumps([{"date":"2026-12-26","s":1802,"km":5},{"date":"2026-12-18","s":1800,"km":10}]),
            "argus-rowLogs":json.dumps([{"date":"2026-12-25T09:00:00Z","s":1000,"m":4000}]),
            "account-workouts:private":json.dumps([workout])}}
        self.assertEqual(performance_export(backup,date(2026,12,27)),{"weekly_running_km":5,"weekly_rowing_km":4,"sessions":2})
