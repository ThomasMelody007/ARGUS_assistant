import tempfile
import unittest
from pathlib import Path
from threading import Event
import wave
from argus_assistant.voice import validate_wav, _consume

class FakeRecognizer:
    def AcceptWaveform(self, data):
        return True
    def Result(self):
        return '{"text":"hello"}'
    def FinalResult(self):
        return '{"text":"world"}'

class VoiceTests(unittest.TestCase):
    def test_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audio.wav"
            with wave.open(str(path), "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(16000)
                f.writeframes(b"\x00\x00" * 100)
            validate_wav(path)
    def test_transcription_aggregation(self):
        self.assertEqual(_consume(FakeRecognizer(), [b"pcm"], Event()), "hello world")

    def test_word_boundary_and_local_wake(self):
        from argus_assistant.voice import wake_suffix,wake_words,listen_for_wake
        from unittest.mock import patch
        from types import SimpleNamespace
        from contextlib import nullcontext
        self.assertIsNone(wake_suffix("they say hey argussy", "hey argus"))
        self.assertEqual(wake_suffix("hey ARGUS check schedule","hey argus"),"check schedule")
        with self.assertRaises(ValueError):wake_words("argus")
        class Rec:
            def __init__(self,phrases):self.phrases=iter(phrases)
            def AcceptWaveform(self,_):return True
            def Result(self):
                import json
                return json.dumps({"text":next(self.phrases)})
            def FinalResult(self):return '{"text":""}'
        device=SimpleNamespace(RawInputStream=lambda **_:nullcontext(SimpleNamespace(read=lambda _: (b"pcm",False))))
        notes=[]
        with patch.dict("sys.modules",{"sounddevice":device}),patch("argus_assistant.voice.recognizer",return_value=Rec(["unrelated","hey argus","show tasks"])):
            self.assertEqual(listen_for_wake("model","hey argus",Event(),seconds=3,notify=notes.append),"show tasks")
        self.assertIn("Wake phrase detected",notes[-1])
        cancelled=Event()
        cancelled.set()
        with patch.dict("sys.modules",{"sounddevice":device}),patch("argus_assistant.voice.recognizer",return_value=Rec([])):
            self.assertEqual(listen_for_wake("model","hey argus",cancelled),"")


    def test_fixed_utility_matching(self):
        from argus_assistant.voice import utility_command
        self.assertEqual(utility_command("Open Calculator."),"Calculator")
        self.assertEqual(utility_command("launch task manager"),"Task Manager")
        self.assertIsNone(utility_command("open powershell"))
        self.assertIsNone(utility_command("open notepad and open calculator"))
