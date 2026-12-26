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
