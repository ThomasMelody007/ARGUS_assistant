# Optional OpenAI cloud provider (preview)

ARGUS defaults to local Ollama. OpenAI cloud requests use the documented
Responses API at a fixed HTTPS endpoint. Only the explicitly submitted prompt
is transmitted; there are no tools, automatic memory retrieval or file uploads.
The request sets `store: false`, but this does not guarantee zero data retention.
The provider's applicable policies and account controls still apply. API usage
may incur separate charges. Choose a model ID supported by your API account.

The API transport has fixture tests; live credentials and real requests are not
yet verified. No API key is bundled or committed.

- https://developers.openai.com/api/docs/quickstart
- https://developers.openai.com/api/docs/guides/streaming-responses
