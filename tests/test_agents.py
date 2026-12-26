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
