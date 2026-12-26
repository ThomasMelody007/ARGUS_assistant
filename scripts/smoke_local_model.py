"""Check real model discovery, selection and streaming with synthetic text only."""
import time
from argus_assistant.ai import Ollama

MODELS = ("smollm2:135m-instruct-q3_K_S", "smollm2:135m-instruct-q2_K")

def main():
    client = Ollama(timeout=90)
    for attempt in range(30):
        try:
            names = client.models()
            break
        except Exception:
            if attempt == 29:
                raise
            time.sleep(1)
    assert set(MODELS).issubset(names), "Provisioned local model missing"
    for model in MODELS:
        started=time.monotonic()
        first=None
        chunks=[]
        for chunk in client.stream(model,[{"role":"user","content":"Say hello in one short sentence."}]):
            if first is None:
                first=time.monotonic()-started
            chunks.append(chunk)
        assert "".join(chunks).strip(), "Local generation empty"
        print(f"{model}: {len(chunks)} chunks; first response {first:.2f}s; total {time.monotonic()-started:.2f}s")
    print("Actual local model selection and streaming passed in isolated network namespace.")

if __name__ == "__main__":
    main()
