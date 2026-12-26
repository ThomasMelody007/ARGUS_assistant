import unittest
from argus_assistant.semantic import vectors,rank_texts

class Provider:
    def embed(self,model,inputs):
        return [(1.,0.) if ("computer" in t or "CPU" in t) else (0.,1.) for t in inputs]

class SemanticTests(unittest.TestCase):
    def test_cosine_normalisation_and_ranking(self):
        self.assertEqual(vectors({"embeddings":[[3,4]]},1),[(.6,.8)])
        ranked=rank_texts(Provider(),"fixture","computer",["golf","CPU health"],2)
        self.assertEqual(ranked[0][0],1)
        self.assertGreater(ranked[0][1],ranked[1][1])
        for bad in [[],[[0,0]],[[float("nan"),1]],[[True,1]]]:
            with self.assertRaises(ValueError):vectors({"embeddings":bad},1)
