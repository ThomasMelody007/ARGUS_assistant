import unittest
from argus_assistant.globe import project,visible_segments

class TestGlobe(unittest.TestCase):
    def test_front_back_and_centre(self):
        x,y,visible=project(60,30,60,30)
        self.assertAlmostEqual(x,0)
        self.assertAlmostEqual(y,0)
        self.assertTrue(visible)
        self.assertFalse(project(-120,-30,60,30)[2])
        self.assertGreater(project(5,0,0,0)[0],0)
        self.assertLess(project(0,5,0,0)[1],0)

    def test_no_lines_across_back_hemisphere(self):
        segments=list(visible_segments([(0,0),(10,0),(180,0),(20,0),(30,0)],0,0))
        self.assertEqual(len(segments),2)
        self.assertAlmostEqual(segments[0][0][0],0)
