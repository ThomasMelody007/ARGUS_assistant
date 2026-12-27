import importlib.util,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from argus_assistant.test_runner import run_tests,plan_tests,OUTPUT_LIMIT

class ProjectRunnerTests(unittest.TestCase):
    def test_real_test_execution_and_nonzero_result(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();tests=root/"tests";tests.mkdir()
            source=tests/"test_example.py"
            source.write_text("import unittest\nclass TestExample(unittest.TestCase):\n def test_pass(self): self.assertEqual(2+2,4)\n")
            with self.assertRaises(PermissionError):run_tests(root,sys.executable,"unittest")
            result=run_tests(root,sys.executable,"unittest",True)
            self.assertEqual(result.status,"completed",result.output)
            self.assertEqual(result.exit_code,0)
            self.assertIn("Ran 1 test",result.output)
            source.write_text("import unittest\nclass TestExample(unittest.TestCase):\n def test_bad(self): self.assertEqual(1,2)\n")
            result=run_tests(root,sys.executable,"unittest",True)
            self.assertEqual(result.status,"failed")
            self.assertNotEqual(result.exit_code,0)
    def test_timeout_and_bounded_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();tests=root/"tests";tests.mkdir()
            source=tests/"test_example.py"
            source.write_text("import unittest,time\nclass TestExample(unittest.TestCase):\n def test_wait(self): time.sleep(30)\n")
            self.assertEqual(run_tests(root,sys.executable,"unittest",True,timeout=1).status,"timed_out")
            source.write_text("import unittest\nclass TestExample(unittest.TestCase):\n def test_output(self): print('x'*500000)\n")
            result=run_tests(root,sys.executable,"unittest",True)
            self.assertEqual(result.status,"output_limit")
            self.assertLessEqual(len(result.output),OUTPUT_LIMIT+100)
    def test_no_tests(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/"tests").mkdir()
            result=run_tests(root,sys.executable,"unittest",True)
            self.assertEqual(result.status,"no_tests",result.output)
    @unittest.skipUnless(importlib.util.find_spec("pytest"),"pytest is not installed in selected interpreter")
    def test_real_pytest_execution_and_no_tests(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();tests=root/"tests";tests.mkdir()
            source=tests/"test_example.py"
            source.write_text("def test_pass(): assert 2+2==4\n")
            result=run_tests(root,sys.executable,"pytest",True)
            self.assertEqual(result.status,"completed",result.output)
            self.assertIn("1 passed",result.output)
            source.write_text("def test_fail(): assert 1==2\n")
            result=run_tests(root,sys.executable,"pytest",True)
            self.assertEqual(result.status,"failed",result.output)
            source.unlink()
            self.assertEqual(run_tests(root,sys.executable,"pytest",True).status,"no_tests")
    def test_env_and_command_scope(self):
        from argus_assistant.test_runner import reduced_environment
        with patch.dict(os.environ,{"EXAMPLE_API_KEY":"secret","OPENAI_API_KEY":"secret","SAFE_TEST_VALUE":"safe"}):
            env=reduced_environment()
            self.assertNotIn("EXAMPLE_API_KEY",env)
            self.assertNotIn("OPENAI_API_KEY",env)
            self.assertEqual(env["SAFE_TEST_VALUE"],"safe")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/"tests").mkdir()
            with self.assertRaises(ValueError):plan_tests(root,sys.executable,"cmd")
