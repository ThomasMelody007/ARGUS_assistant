import unittest
from argus_assistant.memory_retrieval import suggestions,context_prompt
from argus_assistant.preferences import CATEGORY

class RetrievalTests(unittest.TestCase):
    def test_bounded_relevance_and_opt_in_context(self):
        records=[{"title":"Golf training","content":"Drive practice."},
                 {"title":"Travel","content":"CPU diagnostics"},
                 {"title":"Distance units","content":"Miles","category":CATEGORY},
                 {"title":"Secret","content":"Unrelated data"}]
        matches=suggestions("How is my golf training?",records)
        self.assertEqual(matches[0],("Golf training","Drive practice."))
        self.assertNotIn("Unrelated data",repr(matches))
        self.assertEqual(context_prompt("Question",[]),"Question")
        self.assertIn("Drive practice",context_prompt("Question",matches[:1]))
        self.assertNotIn("Miles",context_prompt("Question",matches[:1]))
        with self.assertRaises(ValueError):context_prompt("X"*8000,matches)
