# Security review — development preview

## Trust boundaries

- The Windows account and OS credential vault are trusted. ARGUS does not claim
  protection against malware, administrator access or a compromised user session.
- Personal records are encrypted with separate Fernet keys in Windows Credential
  Manager; database IDs and structure are not encrypted. Settings, public
  aggregate intelligence, diagnostics and exported ZIP containers are not
  encrypted as a whole.
- Ollama is contacted over fixed loopback. ARGUS rejects known cloud model tags,
  but the user must independently disable Ollama cloud functionality.
- Optional OpenAI requests go only to the fixed HTTPS API hostname, with approval
  for each prompt. No automatic tools, memory or local documents are sent.
- OSIRIS collection is restricted to supported hosted HTTPS and local endpoints;
  external provider availability, data terms and data quality are not guaranteed.
- AI responses, imported documents, skill manifests and provider responses are
  untrusted data. Model text cannot register actions or run commands.
- Local skills accept a bounded declarative JSON format and only the system
  summary action. There is no sandbox for untrusted executable extensions.
- Research and coding tools operate on explicitly selected local paths, with
  bounded file reads. Do not select files from untrusted sources; third-party
  parsers are not isolated in a dedicated sandbox.
- Microphone capture and cloud sends are user-triggered. Task notifications show
  counts rather than sensitive titles. There is no camera capture.
- Sensitive agent execution requires individual approval. Cancellation stops
  result delivery but does not necessarily interrupt an already running read.
- Backups exclude keys; recovery requires the original Windows account and
  accessible vault credentials. Manual exports may contain plaintext data.

## Residual risks and release gates

Native Windows Hello, an independently reviewed application lock, external
provider authorisation, authenticated integration protocols, complete backup
recovery tests, isolated extension execution, dependency vulnerability scans,
hardware profiling, and full end-to-end human accessibility and physical-device
testing remain incomplete. Automated tests do not constitute an independent
security audit. Do not use the preview as the only copy of important information.

The repository also includes a dependency-audit workflow using PyPA pip-audit.
It scans installed Windows Python dependencies when dependency configuration
changes or when manually dispatched. Findings or service failures are not
suppressed. This is a known-vulnerability check, not an independent audit of
custom application code or native components.

Reference: https://github.com/pypa/pip-audit

Workspace privacy PIN: optional, stored as a salted scrypt-derived value in the
native vault; startup/manual lock hides the workspace and rate-limits failed
attempts. It is a privacy screen, not cryptographic protection of in-memory
data, Windows Hello, or protection from a person with control of the same OS
account. Background work may continue while the screen is locked.

OFX 2 XML statement imports are limited to explicitly selected local files,
5 MiB and 5,000 posted transactions; DTD/entity declarations, multi-account
statements and currency conversions are rejected. The user reviews the
selected account, counts and sample transactions before an atomic import.
Only hashed transaction identifiers are retained for OFX deduplication.
Amounts, dates and descriptions are encrypted with the existing finance key.
This is not a live bank connection; overlap with manually entered or CSV
records requires review. The preview does not adjust opening or closing
balances and does not store bank account identifiers from the file.

## Local data inventory and selective deletion

Settings → Inspect or erase local saved records lists counts of known local encrypted record stores and derived vector-cache rows, without decrypting content or accessing keys. A deletion requires a fresh inventory, selection of one store, an explicit warning approval and an exact typed confirmation. The action rechecks a bounded ciphertext fingerprint inside a write transaction before deleting that store’s recognised rows and derived cache. Changes after review cause refusal. Vault keys, preferences, public observations, backups and other stores are preserved. SQLite secure_delete is enabled for the transaction, but this is logical deletion, not forensic sanitisation of SSDs, database journals, operating-system caches or backups. Previously loaded UI fields or drafts may remain in RAM; restart ARGUS and refresh. Scheduled workflows may create new data later.
