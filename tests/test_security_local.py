import unittest
from argus_assistant.security import Action, ActionGate, Risk

class SecurityTests(unittest.TestCase):
    def test_gate_denies_unknown_and_unapproved(self):
        executed = []
        gate = ActionGate({"external": Action(Risk.EXTERNAL, executed.append)})
        for name, approved in [("external", False), ("unknown", True)]:
            with self.assertRaises(PermissionError):
                gate.run(name, approved=approved, args=("data",))
        self.assertEqual(executed, [])
        gate.run("external", approved=True, args=("data",))
        self.assertEqual(executed, ["data"])
