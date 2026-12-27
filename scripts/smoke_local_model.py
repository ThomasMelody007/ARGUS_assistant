"""Check real model discovery, selection and streaming with synthetic text only."""
import time
from argus_assistant.ai import Ollama
from argus_assistant.semantic import LocalEmbeddings,rank_texts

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
    embed=LocalEmbeddings(timeout=90)
    model="all-minilm:22m"
    assert model in embed.models(), "Provisioned embedding model missing"
    results=rank_texts(embed,model,"A computer processor uses memory and hardware resources.",
                       ["Fresh strawberries and apples are fruit.","A CPU is the processor of a computer.","Painting a wooden garden fence."],3)
    assert results[0][0]==1, "Real model did not rank the relevant synthetic passage first"
    assert results[0][1]>results[1][1], "Model ranking did not distinguish synthetic texts"
    print("Actual local embedding model returned valid vectors and ranked related synthetic text first in isolation.")

if __name__ == "__main__":
    main()
