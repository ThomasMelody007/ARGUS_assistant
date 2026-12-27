import sys
import unittest
from unittest.mock import patch
from argus_assistant.power_plans import parse_plans,parse_active,list_power_plans,apply_power_plan

A="381b4222-f694-41f0-9685-ff5bb260df2e"
B="8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
LIST=f"Power Scheme GUID: {A}  (Balanced) *\nPower Scheme GUID: {B} (Other (profile))\n"
ACTIVE=f"Power Scheme GUID: {A} (Balanced)"


class PowerPlanTests(unittest.TestCase):
    def test_parse_and_verify_explicit_selection(self):
        self.assertEqual([p.name for p in parse_plans(LIST)],["Balanced","Other (profile)"])
        self.assertEqual(parse_active(ACTIVE),A)
        with patch("argus_assistant.power_plans._run") as run:
            with self.assertRaises(PermissionError):apply_power_plan(B,A)
            run.assert_not_called()
            run.side_effect=[LIST,ACTIVE,"",f"Current: {B}"]
            self.assertEqual(apply_power_plan(B,A,True),B)
            self.assertEqual([call.args for call in run.call_args_list],
                             [("/list",),("/getactivescheme",),("/setactive",B),("/getactivescheme",)])

    def test_stale_and_same_plan_never_apply(self):
        for target,expected,exception in [(B,B,RuntimeError),("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",A,ValueError)]:
            with patch("argus_assistant.power_plans._run",side_effect=[LIST,ACTIVE]) as run:
                with self.assertRaises(exception):apply_power_plan(target,expected,True)
                self.assertEqual(run.call_count,2)
        with patch("argus_assistant.power_plans._run",side_effect=[LIST,ACTIVE]) as run:
            self.assertEqual(apply_power_plan(A,A,True),A)
            self.assertEqual(run.call_count,2)

    def test_actual_windows_read_only(self):
        if sys.platform!="win32":self.skipTest("Windows native read only")
        plans,active=list_power_plans()
        self.assertIn(active,{plan.ident for plan in plans})
        self.assertEqual(apply_power_plan(active,active,True),active) # no system mutation
