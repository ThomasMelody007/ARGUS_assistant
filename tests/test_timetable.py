import tempfile,unittest
from pathlib import Path
from argus_assistant.timetable import Timetable

class Vault:
    def __init__(self):self.keys={}
    def get(self,key):return self.keys.get(key)
    def store(self,key,value):self.keys[key]=value

class TimetableTests(unittest.TestCase):
    def test_weekday_sort_filter_and_validation(self):
        with tempfile.TemporaryDirectory() as d:
            table=Timetable(Path(d)/"timetable.db",Vault())
            a=table.add("Lecture",1,"09:00","10:00","Room A")
            table.add("Lab",1,"11:00","12:00")
            table.add("Seminar",0,"10:00","11:00")
            self.assertEqual([r["title"] for r in table.list()],["Seminar","Lecture","Lab"])
            self.assertEqual(len(table.list(1)),2)
            with self.assertRaises(ValueError):table.add("Invalid",1,"12:00","11:00")
            self.assertTrue(table.remove(a))
