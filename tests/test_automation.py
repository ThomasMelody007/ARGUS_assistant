import unittest
from datetime import datetime
from argus_assistant.automation import parse_skill,run_skill,due
from argus_assistant.agents import AgentRegistry
from argus_assistant.security import Action,Risk

class AutomationTests(unittest.TestCase):
    def test_only_declarative_actions(self):
        skill=parse_skill('{"name":"Health","action":"System monitoring","version":1}')
        registry=AgentRegistry({"System monitoring":Action(Risk.READ_LOCAL,lambda:"OK")})
        self.assertEqual(run_skill(skill,registry).output,"OK")
        bad=AgentRegistry({"System monitoring":Action(Risk.SENSITIVE,lambda:"secret")})
        with self.assertRaises(PermissionError):run_skill(skill,bad)
        for raw in ['{"name":"X","action":"Finance summary","version":1}','{"name":"X","action":"System monitoring","version":1,"code":"evil"}','{"name":"X","action":"System monitoring","version":true}','x'*8193]:
            with self.assertRaises(ValueError):parse_skill(raw)
    def test_schedule(self):
        now=datetime(2026,12,26,10,0)
        self.assertTrue(due(now,9,0,""))
        self.assertFalse(due(now,9,0,"2026-12-26"))
        self.assertFalse(due(now,10,1,""))
        self.assertFalse(due(now,99,1,""))
    def test_manifest_rejects_rich_text_names(self):
        with self.assertRaises(ValueError):
            parse_skill('{"name":"<img>","action":"System monitoring","version":1}')
