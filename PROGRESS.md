# Development progress

v0.1.0 in progress. Initial Windows CI run 51970658346 succeeded for commit 7d701f9. Credential adapter, permission primitives, background tasks, configuration, versioned SQLite migration and rotating logging implemented; latest tests pending CI. Actual credential vault verification, application logging wiring, permission enforcement at future action boundaries and architecture review remain outstanding.

Windows CI run 51972016347 passed for security/background tasks. Runtime now opens the database, writes lifecycle logs, shuts down workers and has a desktop startup smoke test; latest CI pending.

Architecture reference: docs/architecture.md. Migration compatibility and rollback checks added and passed locally. Initial CI built the Windows artifact. Foundation stage 7 (live OS vault) and stage 8 (full error paths) remain open; UI work may proceed in parallel with those checks.

Windows CI run 51972063646 passed for configuration and migrations. Windows batch scripts exist but have not been executed end to end.

Desktop interface milestone started: branded shell, navigation, dashboard and theme selector implemented. Qt UI execution and appearance need Windows CI verification; unsupported sections display Planned.

Credential adapter now explicitly uses Windows Credential Manager (no plaintext fallback). CI exercises a disposable test credential; real vault test pending. Action registry verifies trusted action risk independently of model output; wiring will occur as actions are implemented.

CI 51972419822 passed runtime smoke and build. CI 51972496700 exposed a Windows-only locked SQLite file in the migration test fixture. Fixed by closing temporary connections explicitly; retest pending.

UI now includes theme and dashboard preferences, shortcuts, optional tray controls, status feedback and compact quick access. Qt offscreen tests updated; physical tray verification remains pending.

AI foundation: actual CPU/RAM detection and NVIDIA GPU/VRAM metrics (if nvidia-smi is installed), with conservative hardware-based model size guidance. AMD/Intel VRAM and real model performance remain unverified. Hardware tests passed locally.

Local AI transport implemented: Ollama loopback model discovery, cloud tag filtering, streaming, cancellation and bounded contexts. Protocol tests pass locally against a test server; no real model inference verified yet.

Local AI chat UI now connects to installed Ollama models, streams responses, maintains session-only context and supports cancellation. Requires explicit confirmation cloud features were disabled; real Ollama inference and GUI test pending. Persistent conversation storage deferred until encrypted storage is ready.

Verified: Windows CI 51972723147 and 51972793060 passed, including native vault, migration regression and desktop UI tests. Roadmap checks updated. CI now also runs INSTALL/RUN/BUILD batch scripts and packaged executable smoke test; verification pending.

Memory foundation: encrypted records in a separate SQLite database, with key stored through native credentials, explicit CRUD and keyword search. Local encryption roundtrip and missing-key preservation tests passed using a test credential backend. Semantic retrieval, GUI and live vault-backed memory verification remain outstanding.

Memory UI wired to encrypted store. Editing, search, export and deletion are explicit user actions; offscreen test pending.

Windows CI runs 51972878418, 51972955685 and 51973035647 passed hardware, local protocol and chat UI tests. System page now displays actual CPU, RAM, storage and network throughput with on-demand hardware detection; tests pending latest CI.

Voice foundation: offline WAV transcription and bounded microphone capture via optional Vosk/sounddevice dependencies. WAV validation and transcript aggregation tested locally using fixtures. No model/microphone available to verify real recognition.

Voice interface wired; microphone is off by default and recording is bounded. SAPI speech is opt-in. No actual audio or wake word verification yet.

Local productivity foundation: encrypted planner store supports tasks, events and notes, UTC-normalised deadlines, completion status and due-task queries. Tests passed locally; calendar/email integrations and reminders UI not yet implemented.

Tasks and calendar are wired to the encrypted planner; Windows UI verification pending. External calendar, email, repeating reminders and habit tracking are not yet connected.

Local briefing collects actual planner events, due tasks and system stats, with daily generation while running and user-controlled voice handoff. External feeds and history remain outstanding; scheduling/content tests passed locally.

Research domain: explicit selected-file extraction for text, PDF, DOCX and XLSX; source locations and keyword rank, bounded file/content limits. TXT/DOCX/XLSX tests pass locally. Scanned PDFs/OCR and internet research remain outstanding.

Research UI supports local multi-document selection and keyword search with file/location citations. No data is automatically submitted to AI. Latest GUI tests pending CI.

Coding foundation: read-only source inventory and bounded file preview within an explicitly selected project, ignoring known sensitive filenames, hidden directories and symlinks. Scope tests pass locally; no execution, Git changes or autonomous file writes yet.

Coding page supports approved project selection, language-labelled source preview, and explicit review prompt preparation. User must inspect and send the excerpt themselves; no terminal, Git writes or automatic execution.

Finance foundation: encrypted manual accounts and transactions, GBP/USD/EUR separated balances, monthly income/spending and CSV import with duplicate reporting. Tests pass locally. No bank connections or live data. Identical transactions without provider IDs may be reported as duplicates; manual entry remains available.

Finance UI wired to encrypted ledger. Manual account balances and transaction totals are calculated only from entered/imported records; actual Open Banking authorisation not implemented. UI verification pending.

OSIRIS docs and upstream response shapes verified; implemented hosted/loopback read-only aggregate adapter, stale indicators and historical storage. Fixture tests passed locally. Live endpoint reachability, coverage/licensing and map remain unverified.

OSIRIS dashboard connected to documented aggregate adapters; user explicitly requests collection, rate-limited to one request batch per minute. Full map opens externally; integrated map and live data verification remain outstanding.

Investments backend: manually entered holdings/prices, timestamp-labelled valuations and P&L, separate currency totals, missing-price counts and mathematical projections. Unit tests pass locally. No live securities prices, broker connections, or trading.

Portfolio UI supports manual holdings and prices, per-currency totals and mathematical scenarios. No live prices or autonomous trades. Windows build verification pending.

Predictive research foundation: CSV-based single-feature regression with chronological holdout and purged boundary, actual outcomes and naive baselines. Tests confirm future price changes cannot alter fitted coefficients. User must supply timestamped as-of data; external dataset availability, calibration and genuine predictive usefulness remain unverified.

Predictive UI exposes manual dated dataset evaluation and every holdout prediction versus actual return. No automated market predictions, no paper or real trades; live OSIRIS-to-market feature alignment remains outstanding.

Ecosystem: reviewed available System/Sentinel/Performance/Identity repositories. System export parser matches actual implementation; other products have a documented proposed aggregate interchange schema, not live integration. Vision schema unverified. Local parser tests passed.

Integrations UI shows only imported aggregate snapshots and source time, with no live connection claims.

Agent foundation: four fixed local specialist actions (system, briefing, finance, investment); explicit approval for sensitive data; no agent-planned arbitrary commands, no financial transfers/trades. Tests pass locally. LLM orchestration, collaboration and persistent scheduling remain open.

- Specialist agent desktop page wired to trusted registry; local backend tests and syntax checks passed, Windows UI integration queued.

- Declarative skill manifest parsing, read-only execution validation and daily scheduling policy implemented with unit tests; catalogue and automation UI next.

- Local skill and automation pages implemented. Only system monitoring may be scheduled; arbitrary executable extensions and community marketplace are not implemented. Windows UI tests pending.

- Settings now exposes recent metadata-only application activity; this is a local diagnostics log, not tamper-proof audit evidence. Automation UI regression test added to CI.

- SQLite backup foundation passes local backup-content tests; automatic recovery and vault-key portability not implemented.

- Backup export is now available through Settings with an explicit warning and confirmation; Windows smoke verification pending.

- OpenAI cloud transport verified against protocol fixtures only; no live API key or request. Cloud UI and secure key configuration next.

- Optional OpenAI UI wired to secure key storage and individual prompt approval. Local Ollama remains default; actual cloud generation requires user-owned key and live verification.

- Budget and savings-goal backend unit-tested; desktop controls next. Spending is gross recorded outflow, not adjusted for positive refunds.

- Monthly budget and savings goal controls added to Finance. Backend calculations tested locally; Windows UI smoke verification pending.

- Added notes and opt-in task alerts while application runs; reminder tracking unit tests pass, actual Windows tray delivery remains unverified.
