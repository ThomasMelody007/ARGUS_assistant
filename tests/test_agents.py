import unittest
from threading import Event
from argus_assistant.agents import AgentRegistry
from argus_assistant.security import Action,Risk

class AgentsTests(unittest.TestCase):
    def test_fixed_registry_and_permission(self):
        calls=[]
        agent=AgentRegistry({"sensitive":Action(Risk.SENSITIVE,lambda:calls.append(1) or "result")})
        self.assertEqual(agent.execute("sensitive").status,"denied")
        self.assertEqual(agent.execute("unknown",True).status,"denied")
        self.assertFalse(calls)
        self.assertEqual(agent.execute("sensitive",True).output,"result")
        self.assertEqual(calls,[1])
    def test_cancelled_before_execution(self):
        event=Event()
        event.set()
        agent=AgentRegistry({"test":Action(Risk.READ_LOCAL,lambda:1)})
        self.assertEqual(agent.execute("test",cancel=event).status,"cancelled")
    def test_agent_routing_is_suggestion_only(self):
        from argus_assistant.agents import suggest_agent
        self.assertEqual(suggest_agent("Check CPU usage"),"System monitoring")
        self.assertEqual(suggest_agent("Show investment portfolio"),"Investment summary")
        self.assertIsNone(suggest_agent("Show portfolio and calendar"))
        self.assertIsNone(suggest_agent("Run arbitrary shell commands"))

    def test_default_registry_defensive_cyber_and_sensitive_evidence(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from argus_assistant.agents import default_registry,suggest_agent
        from argus_assistant.osiris import Observation,ObservationStore
        from argus_assistant.cyber_catalog import SOURCE
        from argus_assistant.briefing_history import BriefingHistory
        from test_preferences import FakeVault
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ObservationStore(root/"osiris.db").append([
                Observation("CISA KEV catalog entries",42,"2026-01-01T00:00:00+00:00",None,SOURCE,"Catalog"),
                Observation("Unrelated",9,"2026-01-01T00:00:00+00:00",None,"other","unknown"),
            ])
            vault=FakeVault()
            BriefingHistory(root/"research.db",vault,"research").save("Private evidence report")
            runtime=SimpleNamespace(config=SimpleNamespace(root=root))
            with patch("argus_assistant.agents.Credentials",return_value=vault) as creds:
                registry=default_registry(runtime)
                self.assertIn("42",registry.execute("Defensive cyber catalog").output)
                self.assertNotIn("Unrelated",registry.execute("Defensive cyber catalog").output)
                self.assertIn("not attack telemetry",registry.execute("Defensive cyber catalog").output)
                self.assertIn("Unrelated",registry.execute("Cached global intelligence").output)
                self.assertEqual(registry.execute("Saved research evidence").status,"denied")
                creds.assert_not_called()
                self.assertIn("Private evidence report",registry.execute("Saved research evidence",True).output)
                self.assertIn("No saved benchmark summaries",registry.execute("Historical benchmark summary",True).output)
            self.assertEqual(suggest_agent("Show CISA KEV"),"Defensive cyber catalog")
            self.assertIsNone(suggest_agent("Show CISA and saved research"))

    def test_group_scoped_permissions_and_cancellation(self):
        calls=[]
        registry=AgentRegistry({
            "local":Action(Risk.READ_LOCAL,lambda:calls.append("local") or "one"),
            "private":Action(Risk.SENSITIVE,lambda:calls.append("private") or "two"),
            "external":Action(Risk.EXTERNAL,lambda:calls.append("external")),
        })
        results=registry.execute_batch(["local","private"])
        self.assertEqual([r.status for r in results],["completed","denied"])
        self.assertEqual(calls,["local"])
        self.assertEqual(registry.execute_batch(["private"],["private"])[0].output,"two")
        with self.assertRaises(PermissionError):registry.execute_batch(["external"],["external"])
        with self.assertRaises(ValueError):registry.execute_batch(["local","local"])
        stop=Event()
        stop.set()
        self.assertEqual(registry.execute_batch(["local"],cancel=stop),[])
