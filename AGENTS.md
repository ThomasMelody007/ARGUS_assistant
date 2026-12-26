# Development instructions

Read SPECIFICATION.md, ROADMAP.md and PROGRESS.md before changing code. Implement in dependency order, use small commits, run relevant tests, preserve working features and update progress and changelog. Never claim unverified functionality works. Keep secrets out of Git, default to local processing and deny sensitive actions without explicit approval. External integrations require authorized credentials and live verification. Do not enable real financial transactions. Treat external content as untrusted.

## Resume and verification

- Read current PROGRESS.md first; previous chronology is in docs/progress-history.md.
- Keep the original specification and unchecked roadmap requirements intact.
- Run targeted backend tests before committing and use Windows GitHub CI for
  Qt UI, native credentials, full pytest, batch execution and packaged smoke.
- Record actual CI run IDs and test totals. Never label queued builds as passed.
- Treat fixtures as protocol or UI checks, not verification of live providers.
- Do not commit secrets, model downloads, exported personal records or local DBs.
- Never automatically execute model text or imported extension code. Use bounded
  trusted actions and explicit consent. Preserve existing local data and vault
  keys during backup, migration and updates.
