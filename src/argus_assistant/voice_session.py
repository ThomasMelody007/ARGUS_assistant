"""Bounded local-only multi-turn voice conversation; no tools or side effects."""
from .ai import Cancelled


def answer_question(provider, model, history, question, cancel):
    if cancel.is_set():
        raise Cancelled("Voice session cancelled")
    if not isinstance(question,str) or not 1<=len(question.strip())<=2000 or len(history)>4:
        raise ValueError("Voice session question or history exceeds its limit.")
    messages=list(history)+[{"role":"user","content":question.strip()}]
    answer=""
    for chunk in provider.stream(model,messages,cancel):
        if cancel.is_set():
            raise Cancelled("Voice session cancelled")
        answer+=chunk
        if len(answer)>4000:
            raise ValueError("Spoken response exceeds the session limit.")
    if cancel.is_set():
        raise Cancelled("Voice session cancelled")
    if not answer.strip():
        raise ValueError("No local response received.")
    return messages+[{"role":"assistant","content":answer}]
