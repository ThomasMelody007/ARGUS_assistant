"""Opt-in offline speech recognition using a user-installed Vosk model."""
import json
from pathlib import Path
from threading import Event
import wave

class VoiceUnavailable(RuntimeError):
    pass

def validate_wav(path):
    with wave.open(str(path), "rb") as source:
        if source.getnchannels() != 1 or source.getsampwidth() != 2 or source.getframerate() != 16000:
            raise ValueError("Use 16 kHz, mono, 16-bit PCM WAV audio")
        if source.getnframes() > 16000 * 120:
            raise ValueError("Audio must not exceed two minutes")

def recognizer(model_dir):
    if not Path(model_dir).is_dir():
        raise VoiceUnavailable("Select an installed local Vosk model directory")
    try:
        from vosk import Model, KaldiRecognizer
    except ImportError as exc:
        raise VoiceUnavailable("Install the optional voice dependencies") from exc
    return KaldiRecognizer(Model(str(model_dir)), 16000)

def _consume(rec, chunks, cancel):
    phrases = []
    for chunk in chunks:
        if cancel.is_set():
            break
        if rec.AcceptWaveform(chunk):
            text = json.loads(rec.Result()).get("text", "")
            if text:
                phrases.append(text)
    text = json.loads(rec.FinalResult()).get("text", "")
    if text:
        phrases.append(text)
    return " ".join(phrases)

def transcribe_wav(path, model_dir, cancel=None):
    validate_wav(path)
    rec = recognizer(model_dir)
    with wave.open(str(path), "rb") as source:
        return _consume(rec, iter(lambda: source.readframes(4000), b""), cancel or Event())

def input_devices():
    """Enumerate input-capable devices without opening a recording stream."""
    try:
        import sounddevice as sd
    except ImportError as exc:
        raise VoiceUnavailable("Install the optional voice dependencies") from exc
    result=[]
    try:
        devices=sd.query_devices()
        default=sd.default.device[0]
        for index,row in enumerate(devices):
            if int(row.get("max_input_channels",0))<1:
                continue
            try:
                sd.check_input_settings(device=index,channels=1,dtype="int16",samplerate=16000)
                supported=True
            except Exception:
                supported=False
            result.append({"index":index,"name":str(row.get("name","Unknown microphone"))[:200],
                           "default":index==default,"supported":supported})
    except Exception as exc:
        raise VoiceUnavailable("Microphone enumeration unavailable") from exc
    return result

def record_and_transcribe(model_dir, cancel, device=None, seconds=15, notify=None):
    if not 1 <= seconds <= 30:
        raise ValueError("Recording length is limited to 30 seconds")
    try:
        import sounddevice as sd
    except ImportError as exc:
        raise VoiceUnavailable("Install the optional voice dependencies") from exc
    rec = recognizer(model_dir)
    if cancel.is_set():
        return ""
    with sd.RawInputStream(samplerate=16000, blocksize=4000, device=device, dtype="int16", channels=1) as stream:
        if notify is not None:
            notify("Recording microphone locally")
        def chunks():
            for _ in range(seconds * 4):
                if cancel.is_set():
                    return
                data, overflow = stream.read(4000)
                if overflow:
                    raise VoiceUnavailable("Microphone input overflowed")
                yield bytes(data)
        return _consume(rec, chunks(), Event())


def wake_words(phrase):
    """Fixed token matching, not a fuzzy or general command interpreter."""
    import re
    if not isinstance(phrase,str) or len(phrase)>80:
        raise ValueError("Choose a wake phrase of two to five words")
    words=phrase.casefold().split()
    if not 2<=len(words)<=5 or any(not re.fullmatch(r"[a-z]{1,20}",w) for w in words):
        raise ValueError("Choose two to five English words for the local recognizer")
    return tuple(words)


def wake_suffix(text,phrase):
    """Return the words following a complete wake phrase, or None."""
    words=text.casefold().split()
    wanted=wake_words(phrase)
    for index in range(len(words)-len(wanted)+1):
        if tuple(words[index:index+len(wanted)])==wanted:
            return " ".join(words[index+len(wanted):])
    return None


def listen_for_wake(model_dir,phrase,cancel,device=None,seconds=60,notify=None):
    """Explicit, bounded microphone session. Capture one draft; do not submit it."""
    wake_words(phrase)
    if type(seconds) is not int or not 1<=seconds<=60:
        raise ValueError("Wake sessions are limited to 60 seconds")
    try:
        import sounddevice as sd
    except ImportError as exc:
        raise VoiceUnavailable("Install optional voice dependencies") from exc
    rec=recognizer(model_dir)
    if cancel.is_set():return ""
    activated=False
    wait_blocks=0
    with sd.RawInputStream(samplerate=16000, blocksize=4000,device=device,dtype="int16",channels=1) as stream:
        if notify:notify("Wake listening locally · microphone on · max 60 seconds")
        for _ in range(seconds*4):
            if cancel.is_set():return ""
            data,overflow=stream.read(4000)
            if overflow:raise VoiceUnavailable("Microphone input overflowed")
            endpoint=rec.AcceptWaveform(bytes(data))
            if cancel.is_set():return ""
            if endpoint:
                text=json.loads(rec.Result()).get("text","")
                if activated and text:return text
                if not activated:
                    suffix=wake_suffix(text,phrase)
                    if suffix is not None:
                        if suffix:return suffix
                        activated=True
                        if notify:notify("Wake phrase detected · speak your question now")
            if activated:
                wait_blocks+=1
                if wait_blocks>=40:break
        if cancel.is_set():return ""
        tail=json.loads(rec.FinalResult()).get("text","")
        return tail if activated else wake_suffix(tail,phrase) or ""


def utility_command(text):
    """Recognise only complete, fixed local utility commands."""
    from .computer import APPS
    if not isinstance(text,str) or len(text)>100:return None
    words=" ".join(text.casefold().split()).rstrip(".!?")
    for name in APPS:
        if words in (f"open {name.casefold()}",f"launch {name.casefold()}"):
            return name
    return None
