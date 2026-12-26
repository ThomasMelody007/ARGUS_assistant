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
