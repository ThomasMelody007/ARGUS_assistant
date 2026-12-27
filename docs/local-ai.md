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

For local document semantic search, the optional **Reuse encrypted document
vectors** checkbox retains a single vector snapshot under the encrypted
research database key. It contains a digest of the selected excerpts and
model identity, not the original files, paths or query. Select the same
documents again to reuse it. A different selected excerpt set or model
invalidates the snapshot when a new persistent search is requested. Clear
vectors explicitly to discard it. Previously exported backups may contain
older encrypted snapshots. This is not background indexing or unrestricted
AI access to the filesystem.

## Image intelligence

Research → Open local image analysis: select a PNG/JPEG, review the decoded
preview (maximum 1,600 pixels along the longer edge), enter the ID of an
already-installed local vision model and explicitly approve processing.
The prepared PNG has no original metadata or filename attached. ARGUS uses
the fixed loopback [Ollama vision chat API](https://docs.ollama.com/capabilities/vision)
and does not request remote inference. Disable Ollama cloud features first.
The answer is model-generated, not verified OCR. Large images, unsupported
models, missing Ollama and malformed results produce unavailable states.
No automatic camera access, persistence or image-driven actions.
