# Local AI setup

ARGUS uses Ollama's documented local HTTP endpoints /api/tags and /api/chat. Install Ollama for Windows separately, download a local model appropriate for your hardware and start the local server on port 11434. To enforce local-only processing, disable Ollama cloud features using OLLAMA_NO_CLOUD=1 (restart Ollama), or set disable_ollama_cloud in the Ollama server configuration. ARGUS connects directly to 127.0.0.1 and excludes cloud model names/metadata; it cannot verify the external Ollama process's configuration itself.

Official references:
- https://docs.ollama.com/quickstart
- https://docs.ollama.com/capabilities/streaming
- https://docs.ollama.com/faq

The transport is tested against a local protocol fixture; genuine model inference must be tested on a machine with Ollama and an installed model.
