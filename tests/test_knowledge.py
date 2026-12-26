import tempfile,unittest
from pathlib import Path
from argus_assistant.knowledge import local_search,search_knowledge
from argus_assistant.memory import MemoryStore
from argus_assistant.planner import Planner
from argus_assistant.briefing_history import BriefingHistory
from test_goals import Vault


class KnowledgeTests(unittest.TestCase):
    def test_explicit_sources_and_matches(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);vault=Vault()
            MemoryStore(root/'memory.db',vault).save('Study','Private security course')
            Planner(root/'planner.db',vault).add('note','Project',notes='Security notes')
            Planner(root/'planner.db',vault).add('task','Task',notes='Security task not a note')
            BriefingHistory(root/'research.db',vault,'research').save('Security evidence line 1')
            rows,missing,limited=local_search(root,vault,'security',['Personal notes'])
            self.assertEqual([r.title for r in rows],['Project'])
            self.assertEqual(missing,[])
            self.assertFalse(limited)
            rows,_,_=local_search(root,vault,'security',['Memories','Personal notes','Saved research'])
            self.assertEqual(len(rows),3)

    def test_unselected_providers_not_accessed(self):
        calls=[]
        def bad():calls.append('called');raise RuntimeError()
        providers={'Memories':lambda:[('Name','x'*2000+'keyword')],'Saved research':bad}
        rows,missing,_=search_knowledge('keyword',['Memories'],providers)
        self.assertEqual(calls,[])
        self.assertIn('keyword',rows[0].excerpt)
        self.assertLessEqual(len(rows[0].excerpt),1220)
        _,missing,_=search_knowledge('keyword',['Saved research'],providers)
        self.assertEqual(missing,['Saved research'])
        with self.assertRaises(ValueError):search_knowledge('',[],providers)
