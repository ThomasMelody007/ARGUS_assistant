import unittest
from argus_assistant.coding_prompts import prepare_coding_task,TASKS

class CodingPromptsTests(unittest.TestCase):
    def test_all_selected_tasks_and_generation(self):
        for task in TASKS:
            if task=="Generate new code":
                prompt=prepare_coding_task(task,"Make a simple CLI.")
                self.assertNotIn("Source excerpt",prompt)
                self.assertIn("Make a simple CLI.",prompt)
            else:
                prompt=prepare_coding_task(task,"Explain defaults","app.py","print('hello')")
                self.assertIn("app.py",prompt)
                self.assertIn("untrusted JSON string",prompt)
                self.assertIn("print('hello')",prompt)
            self.assertIn("Do not execute commands",prompt)
            self.assertLessEqual(len(prompt),8000)
    def test_bounds_and_missing_selection(self):
        with self.assertRaises(ValueError):prepare_coding_task("Generate new code")
        with self.assertRaises(ValueError):prepare_coding_task("Explain selected code")
        with self.assertRaises(ValueError):prepare_coding_task("Generate new code","a"*1501)
        self.assertIn("Excerpt truncated",prepare_coding_task("Review selected code","","app.py","a"*5000))
        with self.assertRaises(ValueError):prepare_coding_task("Review selected code","","app.py",'"'*4300)
