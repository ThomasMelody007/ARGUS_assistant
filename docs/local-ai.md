# Local AI setup

ARGUS uses Ollama's documented local HTTP endpoints /api/tags and /api/chat. Install Ollama for Windows separately, download a local model appropriate for your hardware and start the local server on port 11434. To enforce local-only processing, disable Ollama cloud features using OLLAMA_NO_CLOUD=1 (restart Ollama), or set disable_ollama_cloud in the Ollama server configuration. ARGUS connects directly to 127.0.0.1 and excludes cloud model names/metadata; it cannot verify the external Ollama process's configuration itself.

Official references:
- https://docs.ollama.com/quickstart
- https://docs.ollama.com/capabilities/streaming
- https://docs.ollama.com/faq

The transport is tested against a local protocol fixture; genuine model inference must be tested on a machine with Ollama and an installed model.

## Optional semantic search

Local semantic ranking uses Ollama's documented `/api/embed` endpoint with a
separately installed local embedding model. The app bounds inputs and validates
vectors, then ranks cosine similarity with one model for the query and all
passages. No embeddings are sent to a cloud provider or stored in a plaintext
database. This is on-demand search, not a persistent vector index. Actual
embedding-model inference requires a local Ollama installation and is not yet
verified in this environment.

Reference: https://docs.ollama.com/capabilities/embeddings
