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


## Later development checkpoint

# Development progress — current checkpoint

**Status:** Active development; preview v0.1.0, not stable v1.0.0.
**Last confirmed Windows CI at checkpoint:** [51977155170](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/51977155170), commit `b27cfce`: **77 tests passed**. INSTALL.bat, offscreen RUN.bat, BUILD.bat, portable executable, temporary user-level installation, installed executable smoke, uninstallation and artifact upload succeeded. Later recurring-payment analysis, diagnostic export, privacy mode and dependency scan are in CI. Historical milestone notes are preserved in [docs/progress-history.md](docs/progress-history.md).

## Working preview and verification boundaries

| Area | Current implementation | Still open |
| --- | --- | --- |
| Foundations | Config, transactional migration, native Windows vault, metadata logs, worker pool, startup/packaged smoke | Update/rollback, clean installer/uninstaller |
| Desktop | Branded navigation, themes, dashboard cards, tray, shortcuts, compact view | Physical tray and full accessibility/layout tests |
| AI | Actual hardware estimates, bounded local Ollama, separate optional OpenAI prompt with vault key and consent | Real local inference, AMD/Intel GPU detection, live OpenAI, persistent chats, model routing |
| Memory | Encrypted local memory CRUD, search, delete/export | Semantic retrieval, personalised context and comprehensive key recovery |
| Voice | Vosk/SAPI interfaces, fixtures, bounded microphone and WAV flow | Physical audio hardware, wake word, speech accuracy and latency |
| Productivity | Local encrypted events, tasks, notes, task reminders in latest build | External calendar/email, habits, recurring timetable and reliable OS alerts |
| Briefing | Daily local calendar, due tasks and system summary, voice handoff | Weather, news, fitness, external feed integration and history |
| Research | Bounded selected documents, text/table extraction, keyword search, source locations | Live web research, OCR, semantic retrieval, reports and comparison |
| Coding | Read-only selected project inventory and source excerpt transfer to local chat | GitHub auth, edits, terminal/test execution, safe project modification |
| Finance | Encrypted manual balances, transactions and CSV imports; budgets/goals in latest build | Live authorised bank feeds, categorisation, reports, subscriptions and reconciliation |
| Investments | Manual holdings, prices, P&L and projections | Market feeds, broker authorisation, dividends, watchlists, allocation |
| Global intelligence | OSIRIS read-only aggregate adapters and history, external map link | Live endpoint access, full embedded map/layers, other feeds, licensing |
| Predictive intelligence | Historical input CSV and chronological out-of-sample benchmark, no leakage | Live data alignment, calibration, broader models, portfolio validation |
| ARGUS ecosystem | Actual ARGUS System telemetry import plus proposed aggregate formats | Live authenticated providers, partner exports, automatic notifications |
| Agents | Fixed system/briefing/financial summary registry, per-run approvals, UI and fixture tests | Broader AI agents, model routing and collaboration |
| Skills/automations | Allowlisted declarative skill installation/removal and daily system summary | Community catalogue, safe executable isolation, richer workflow builder |
| Privacy | Vault keys, encrypted records, request consent, bounded local diagnostic viewer, backup export | App lock/Hello, recovery verification, independent security review |
| Release | Windows portable development build produced by CI | Stable installer, signing, update/rollback, manual real-device acceptance, release tag |

## Testing notes

The execution workspace does not have PySide6 or pytest installed; the complete
suite runs on GitHub Windows CI. Local backend unittest modules and compilation
are run before pushes. Every UI fixture test is exercised by Windows CI. A
successful offscreen test is not physical-device or live-provider validation.

Financial values are manual/imported, not live balance or investment advice. No
financial orders or transfers are enabled. Historical forecasts are mathematical
research benchmarks, not validated future predictions. Local AI is contingent on
the user's Ollama configuration; optional cloud AI transmits only the consented
prompt. No actual external service credentials were used for development.

## Resume next

1. Verify remaining CI runs and resolve regressions, keeping notes and evidence.
2. Continue local features and hardening where credentials are unnecessary.
3. Verify live Ollama, voice devices, OpenAI and OSIRIS with authorised resources.
4. Implement and validate official bank, calendar, market and partner integrations
   only when provider access and consent are available.
5. Finish security, packaging, clean installation, upgrade and recovery gates.
6. Audit every unchecked specification and roadmap requirement before release.

Do not mark a stage complete solely because it has a placeholder interface.
Do not publish a v1.0.0 release until the definition of done is satisfied.

- Finance import now commits atomically under one SQLite write transaction, with rollback regression coverage. Windows CI pending.

- System utility and process discovery foundations unit tested. Native OS launch requires desktop confirmation and physical verification; arbitrary command execution remains unavailable.

- Computer utilities UI wired to bounded actions. Actual physical Windows utility launch is not yet verified; no process termination or arbitrary script execution.

- Weather adapter passes normalisation and no-request-before-consent tests. Live service access and terms remain to be verified; manual briefing UI next.

- Weather UI now allows manual lookup and inclusion in briefings for 30 minutes. Weather protocol fixture tests pass; live source unavailable for verification.

- Local evidence reports now group cited matching passages by document and explicitly label non-matches; no automated factual conclusions. Backend unit test passes.

- Manual finance and investment summaries integrated into explicit individual briefing requests; automated schedules remain financial-data-free.

- Daily habits backend and history tested locally; desktop controls next.

- Habit tracking desktop tab implemented; Windows UI smoke verification queued.

- Weekly timetable backend implemented and unit-tested; UI and briefing integration next.

- Weekly timetable UI and daily briefing integration implemented; recurring entries use local wall-clock time and do not generate external events.

- User-level Windows installation/removal scripts and isolated CI coverage added. These are script-based installers, not a signed MSI or production auto-updater. Native execution pending CI.

- Investment tracking additions pass unit tests. Dividends are separate manual records; no live prices or dividend feed, and allocation excludes unpriced holdings.

- Manual tracking UI now exposes watchlist and dividend CRUD, same-currency allocation and recent manual price history. Windows CI pending.

- Four additional UI roundtrip tests queued for Windows CI.

- Scoped file search backend unit-tested; desktop tab next.

- File search UI implemented and queued for Windows smoke tests.

- Backup validation and same-key recovery fixture tests passed. Actual Windows vault recovery after physical reinstall remains a separate release gate.

- Backup validation UI now available; full Windows CI pending.

- Recurring payment heuristic unit-tested; identifies possible recurring outflows, not confirmed subscriptions or direct debits. UI next.

- Potential recurring outflows UI wired; no actual future payments, bank authorisations or transactions.

- System diagnostic report export implemented and fixture-tested; Qt smoke queued.

- Settings external-provider master opt-in added and tested for persistence. Cloud UI regression now checks that default-off mode prevents submission.

- Dependency scan workflow added; first live vulnerability report pending.

- Chat archive backend passes encryption and roundtrip tests. No automatic memory retrieval/cloud sharing. Archive UI next.

- Local conversation archive UI now available; full Windows CI pending.

- First vulnerability audit run 51977447462 correctly failed: 23 known vulnerabilities in 3 packages. Report retained; affected package/version and fixed-version summary added to CI logs for triage. No findings have been suppressed.

- Audit artifact 17923616355 identified pip 24.0, pytest 8.4.2, and setuptools 65.5.0. Updated install/update bootstrap floors to pip 26.2 and setuptools 84.1, plus pytest 9.0.3. These are the reported fixed versions; confirm package resolution, regression tests and second scan before considering remediation validated.

- Privacy PIN backend unit-tested. UI lock overlay/rate limiting next; Windows Hello and security-boundary guarantees remain out of scope for this preview.

- Privacy PIN dialog and workspace hiding integrated. Physical startup/shortcut/tray behavior and Windows Hello remain unverified. CI pending.

- Dependency audit remediation verified: run 51977760317 succeeded, reporting no known vulnerabilities in the scanned packages (installed pip 26.3.1, setuptools 84.2.1). Full Windows build with upgraded dependencies pending. Added workspace lock and archive UI fixture regression tests.

- Selected-memory local prompt preparation added. Semantic retrieval and automatic personalised context routing remain unimplemented.

- Semantic ranking backend tested against fixture embeddings. Real local embedding models and performance remain unverified; desktop integration next.

- Local semantic search UI implemented; requires the user's installed embedding model and verified offline Ollama configuration. No persisted index, cloud inference or automatic context injection.

- Local semantic API now tested against an actual loopback HTTP fixture, including cloud tag rejection; real model inference remains unverified.

- Idle worker polling optimisation applied. Scheduled reminders and automation timers still run as required; full Qt regression CI pending.

- Windows UI preview artifact generation added; visual inspection of the rendered dashboard, AI, finance, system and settings screens pending.

- Web research citation parsing and no-request-before-approval tests pass. Actual model web search requires an authorized OpenAI API key and supported model; not live-tested.

- Public research UI added; real web search requires user-owned OpenAI API access and remains unverified. Cited results are escaped and displayed with safe HTTPS links.

- Actual Windows offscreen screenshots revealed missing glyphs; added licensed bundled Open Sans fonts, explicit registration and package-data collection. Re-render and visual validation pending.

- Dashboard now shows actual local system and optional provider status rather than static placeholders. Visual re-render pending.

- Expanded trusted local specialists and deterministic routing suggestions; no model-based delegation or autonomous multi-agent execution yet.

- Bundled original icon assets and wired the packaged executable icon. Build and visual verification pending.

- Inspected all five Windows-rendered UI previews after font/dashboard changes. Text and dashboard cards now render correctly; AI Chat bottom controls needed better visible-tab sizing, addressed and re-render pending.

- Git status backend now tested against a real temporary local repository; index bytes remain unchanged. GitHub authentication and mutation workflows remain unimplemented.

- Local Git status visible in desktop Coding page. Remote GitHub integration, repository edits, and automated command execution remain open.

- Verified the adaptive-tab local chat screenshot from artifact 17924660377: prompt and send/cancel/new-chat controls are fully visible at 1280×800. Added light and compact screenshot coverage.

- Calendar import uses icalendar parser for timed UTC/timezone-aware events. Recurring, all-day, floating and malformed events are skipped rather than guessed. New dependency and fixture tests require Windows CI; no live calendar sync yet.

- Manual ICS calendar import exposed to the Calendar tab. Windows CI validates the new parser and dependency audit; no live sync or recurrence import.

