import unittest
from threading import Event
from argus_assistant.voice_session import answer_question
from argus_assistant.ai import Cancelled

class VoiceSessionTests(unittest.TestCase):
    def test_bounded_local_history_and_cancellation(self):
        class Provider:
            def stream(self,model,messages,cancel):
                self.last=messages
                yield "Local answer"
        provider=Provider()
        cancel=Event()
        history=answer_question(provider,"fixture",[],"First",cancel)
        history=answer_question(provider,"fixture",history,"Second",cancel)
        history=answer_question(provider,"fixture",history,"Third",cancel)
        self.assertEqual(len(history),6)
        self.assertEqual(provider.last[-1]["content"],"Third")
        with self.assertRaises(ValueError):answer_question(provider,"fixture",history,"Fourth",cancel)
        cancel.set()
        with self.assertRaises(Cancelled):answer_question(provider,"fixture",[],"Stop",cancel)
