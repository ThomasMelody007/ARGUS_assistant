# Development progress — current checkpoint

**Status:** Active development, development preview v0.1.0 (not v1.0.0).
**Last verified Windows run:** [52007937652](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52007937652), commit `307cbcd` — **132 tests passed**, seven UI screenshots, source and packaged startup, installation and removal all succeeded.
**Latest verified dependency scan:** [51979413480](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/51979413480) — passed. An earlier audit found 23 known vulnerabilities in pip, setuptools and pytest; upgraded version floors and rerun passed. Calendar dependency scan also passed.
**Visual verification:** actual Windows screenshots showed missing glyphs; bundled Apache-licensed Open Sans fonts corrected that issue. The redesigned dashboard and adaptive chat layout were inspected at 1280×800. Light theme inspected; compact screenshot revealed partially clipped Send controls despite the first geometry assertion passing. Strengthened assertion to the scroll viewport and adjusted label sizing; run 51980465214 passed and the rendered compact screenshot was visually checked. This is offscreen UI validation, not physical accessibility certification.

Full chronological implementation and verification records: [docs/progress-history.md](docs/progress-history.md).

## Working preview and verification boundaries

| Area | Implemented preview | Remaining work |
| --- | --- | --- |
| Foundation | Transactional SQLite, native Windows credentials, worker pool, local metadata logs, tests, source and portable Windows builds, user-level install/removal | Physical deployment, active workspace upgrade/rollback and key recovery |
| UI | Branded dashboard with live CPU/RAM, themes, tabs, quick navigation, shortcuts, tray, icon, bundled fonts, actual CI screenshots | Full responsive/accessibility review and physical tray/notification behavior |
| AI | Hardware recommendations, local Ollama streaming, isolated optional OpenAI prompt, encrypted chat archives, explicit local memory context, local embedding ranking | Live model inference and performance, AMD/Intel GPU mapping, automatic model routing, persistent vector storage |
| Voice | Offline Vosk/WAV and bounded recording, Windows speech UI, manual handoff | Actual microphone and audio output, wake word, latency, continuous hands-free flow |
| Productivity | Local tasks/events/notes, daily habits, weekly timetable, task reminders; timed ICS import, assignments, goals, local email drafting and weekly reviews | Live calendar/email, recurrence expansion, external university/email integration and alarms when app closed |
| Briefing | Date, local tasks/calendar/timetable/system, approved recent weather and manual finance/portfolio summaries, explicit encrypted history; configurable sections and upcoming deadlines | Live data feeds, personal news, travel, fitness and physical spoken briefing tests |
| Memory | Encrypted CRUD, keyword search, explicit context handoff, on-demand local embeddings | Actual semantic inference and approved automatic retrieval |
| Finance | Manual encrypted accounts, atomic statement import, balances, budgets, savings, estimated recurring outflows | Authorised banking, live reconciliation, auto categorisation, reports and cash-flow modelling |
| Investments | Manual holdings, price history, valuations, P&L, allocations, dividends, watchlist and mathematical projections | Live prices, broker access, authenticated investment data and risk analysis |
| Research | Bounded local document discovery/extraction, explicit evidence history, local knowledge search, summary prompt handoff, local embeddings, optional public web-search tab with validated clickable citations | Real model web research, OCR, robust source quality evaluation and persistent document index |
| Coding | Scoped source inventory/preview, static Python syntax checks and editable local review prompt, read-only Git status | GitHub authentication, approved edits, automated testing and terminal workflows |
| Computer | System readings and report export, explicit Windows utility launch, registered application inventory, process list, scoped name search and approved file copying/folder creation | Actual utility launches on physical Windows, volume/settings, additional file controls and process management |
| Global intelligence | OSIRIS aggregate adapters, historical observations, external map and cached specialist | Live API verification, embedded map/layers, partner data/licensing, additional feeds |
| Predictive research | Chronological CSV benchmark, purge boundary, naive baselines, evaluated historical outcome | Data alignment, genuine validated forecast model, calibration, exposure and paper-trading simulation |
| ARGUS ecosystem | Actual ARGUS System export import, proposed aggregate partner schema | Live authenticated feeds from System/Sentinel/Vision/Performance/Identity and notifications |
| Agents | Fixed approved specialists, intent suggestions, local cancellation and metadata activity | Broad AI model routing, collaboration, specialist coverage and real external actions |
| Skills | Strict local declarative format and opt-in daily system automation | Community catalogue, isolated executable extension runtime and richer workflow builder |
| Security | Default-off provider gate, explicit consent, native key storage, backup verification and staging-folder recovery, screen-privacy PIN, successful dependency scan | Windows Hello, independent review, physical reinstall/key recovery, complete data lifecycle and supply-chain tests |
| Release | CI portable executable, user-level install/remove and verified offscreen previews | Signed production installer, secure updates/rollback, final full spec audit and stable tag |

## Resume next

1. Check current Windows CI for upcoming briefing deadlines, knowledge-source UI and static Python analysis; resolve any regressions without suppressing findings.
2. Continue remaining local roadmap features, especially accessibility and upgrade/recovery.
3. Verify Ollama and physical audio/hardware, then authorised commercial provider access when available.
4. Implement remaining external integrations with official scoped authentication and consent.
5. Audit all specification and roadmap requirements and only publish v1.0.0 after release gates pass.

## Verification rules

- Full pytest, Qt, native vault, packaging and install/remove tests run on Windows CI; this Linux scratch environment lacks PySide6, pytest and the latest calendar library. Run available local backend unittest modules and syntax checks before commits.
- Fixtures are not live-provider verification. Offscreen automated tests are not real-device acceptance.
- No financial trades/transfers, arbitrary AI tool execution, or downloaded Python extension execution are enabled.
- Keep user keys and real data outside Git. Do not claim production security based only on dependency scan.
- User has approved meaningful incremental commits; keep CHANGELOG.md and this checkpoint current.

- Light-theme screenshot verified readable. Compact screenshot showed chat controls below viewport; added window-height adaptive transcript and a compact visibility regression test. Re-rendered and visually checked in run 51980465214.

- Local Ollama model discovery now recommends an installed candidate based on file size and memory headroom. Real GPU offload, model capabilities and inference speed remain unverified.

- Windows CI 51979715647 failed the newly added compact chat visibility assertion (button bottom 671 vs viewport 650). Reduced compact transcript height by a further 90 pixels; test remains intact and retest queued.

- Added markup rejection/plaintext display protections for untrusted local manifest names, URLs, notes and hardware metadata; unit tests passed.

- Source update workflow now checks refusal of dirty tracked changes, real local fast-forward update and updated application startup. First Windows update-job result pending; this is not a signed production updater.

- Windows source-update workflow [51980077010](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/51980077010) passed dirty-change refusal, isolated fast-forward and updated startup.

- Added local university assignment tracking (module, deadline, notes and completion), included in due reminders and briefing. Backend and Windows UI verified in run 51980465214.

- Added separately encrypted personal goals with editable manual progress, notes, target date and status; included in backups. Backend and Windows UI passed in run 52005251797.

- Added encrypted briefing history, requiring explicit approval before storing each generated report. Backend and Windows UI consent verification passed in run 52005329080.

- Added weekly review with opt-in Sunday scheduling while running, explicit unknown historical completion dates, local habit and manual goal summaries. Windows scheduling and desktop tests passed in run 52005494954 (105 tests).

- Added local email draft editing and encrypted storage with explicit local chat handoff; no recipient field included in AI prompt. Windows UI passed in run 52005622668 (108 tests). Actual mailbox access and sending remain unavailable.

- Added explicitly saved local research evidence history with separate encryption key and backup support; Windows CI passed in run 52005751940. Web research history remains open.

- Added local document discovery by supported extension and modification time; bounded traversal and no symlink/junction traversal. Windows CI passed in run 52005827564.

- Local research output now shows file modification/extraction provenance; PDF text extraction and encrypted-PDF rejection tested with a generated document. This is not source reliability or OCR verification.

- Added reviewable local document summary prompts using selected bounded excerpts and source markers, without automatic model submission. Live local inference remains unverified.

- Added approved local file copying (no overwrite, 256 MiB cap) and folder creation; no automatic model actions, deletion or rename. Backend and Windows tests passed in run 52006081443.

- Available local unittest suite passed 87 tests; 18 modules require absent UI/test/calendar dependencies and are covered by Windows CI. Added explicit desktop consent and discovery tests; queued.

- Added Windows registered-application discovery, metadata-only, including fixture tests and a real Windows registry-read test passed in run 52006313105. This does not launch or close arbitrary apps.

- Added verified recovery extraction into a separate new folder, refusing existing target and requiring approval. Backend tests passed; physical key recovery and active workspace migration remain open.

- Added desktop recovery-approval test confirming denied extraction does nothing, approved extraction preserves current data and creates a separate recovery copy. Windows CI passed in run 52006501605.

- Added local personal knowledge search with source opt-in (memories, notes, research) and bounded keyword-ranked excerpts. Windows CI passed in run 52006612304. Persistent semantic indexing remains open.

- Added configurable daily briefing section selection and compact output; disabled sections are not accessed, and omitted list entries are disclosed. Windows CI passed in run 52006740887.

- Added upcoming seven-day deadlines and explicitly approved manual account balances/recurring-outflow estimates to daily briefing. No confirmed payment claims; backend and Windows CI passed in run 52006855165.

- Current available local backend run: 95 tests, one expected Windows registry-only skip, 22 dependency-limited modules reserved for Windows CI. Added dedicated knowledge-source selection UI test.

- Added static Python syntax/structure analysis, proof fixture that selected code is not executed, and tightened project scan bounds/junction exclusion. Backend passed; full Windows CI pending.

- Added dedicated desktop test confirming the syntax analysis does not execute selected code. Windows CI pending.

- Current roadmap checkpoint: 139 checked of 370 checklist items (including verified local preview scope); 231 remain open. Continue with unresolved requirements, and never treat this ratio as a production-readiness measure.

- User reported source INSTALL/RUN would not launch. Existing scripts required the Python 3.11 launcher and silently closed on failures. Added compatible interpreter detection, non-destructive environment repair, automatic installation from Run, persistent local diagnostics and visible failure prompts. Awaiting Windows regression validation; user-specific root cause not yet confirmed.

- Launcher run 52007937705 passed the actual clean-folder automatic repair and second launch on Python 3.11/3.12, but the deliberate missing-source failure left PowerShell LASTEXITCODE=1 after the assertions. Fixed regression harness to check exact nonzero codes/messages then explicitly exit 0; rerun pending. Source update run 52007937656 passed.

- Launcher regression [52008188513](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52008188513) passed on Windows Python 3.11 and 3.12: fresh ZIP extraction into a path with spaces, preservation of incomplete environment, automatic install via RUN, repeated install/start, and exact missing-source failure messages. Full build [52007937652](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52007937652) passed 132 tests and packaged/user-level install smoke. Python 3.13 and 3.14 detection is implemented but not separately verified; physical user PC still unverified.

- User screenshot confirmed modern Python install manager reported missing 3.11 despite the earlier launcher probe treating it as available. Replaced probe with exact exit status and explicit Python-generated sentinel, plus fallback to other versions and clear runtime installation guidance. Added regression for unavailable runtime exit responses. Windows launcher run [52008854646](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52008854646) passed both Python 3.11 and 3.12, including the simulated negative return code and zero-without-Python probe, successful fallback to installed Python, and explicit no-runtime guidance. Physical user PC not yet verified.

- Added opt-in spending categorisation for blank manual/CSV categories using exact normalised description, account, amount direction and consistent earlier manually labelled history. Inferred labels are visibly marked and not reused as training history; no historical records are altered. Six finance backend tests passed, including new ambiguity, future-date, CSV and account-isolation tests; desktop regression pending Windows CI. Roadmap stage remains open until verified.
- UI redesign remains deferred: saved user visual references inform a later distinct ARGUS dark command-centre layout, finance dashboard, voice visualisation and global intelligence view. Prioritise functioning workflows and data integrations first.

- Added local unusual-spending review tab using recent transactions, prior distinct payment dates, a median baseline and account/currency isolation. Not a fraud detector or a real-time bank notification. Two targeted backend tests passed; dedicated desktop regression queued. Full notification roadmap stage remains open.
- Windows builds 52008854597 and 52009047259 completed successfully after the runtime-probe installer fix.
- Added per-account cash flow scenario using three prior complete calendar months, normalised to a 30-day period, no currency conversion, no future-dated entries, and insufficient-history states. Four financial-insight backend tests passed (two cash flow, two spending review), dedicated Qt tests pending in Windows CI. This is a recorded-data scenario, not verified bank balances or a prediction of payment obligations.
- Added recorded net-worth workspace combining manually recorded account balances and priced portfolio value by currency, excluding future transactions and unpriced holdings, with explicit encrypted valuation history. Two backend tests passed; UI regression queued. Actual exchange rates, live quotes, unrecorded assets/liabilities and complete net worth remain unverified.
- Added public USGS M2.5+/M4.5+ rolling 24-hour earthquake counts with explicit external-connection opt-in, a separate collection action, bounded schema validation and stored aggregate timestamps. Official source: https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php (2.5+ past-day GeoJSON feed). Three protocol/parser tests passed. Separate live public-feed CI and full Windows build pending; earthquake-only subset of natural-disaster scope, not all hazards.
- Windows CI verified categorisation (52009649289, 135 passed), spending review (52009744573, 138 passed) and cash flow (52009838302, 141 passed), including desktop/package/install smoke. Marked automatic categorisation and recorded cash-flow scenario checked; real bank alerts remain open. Separate public USGS live smoke 52010054005 passed actual schema and freshness checks. Windows USGS build still pending.
- Added optional daily briefing section for latest stored aggregate observations by metric/source. Explicitly labels collection age, provider quality and source, no network during scheduled generation. Six briefing tests and two OSIRIS tests passed; dedicated desktop test pending. Full available backend suite before this change ran 107 tests, one Windows-only skip.
- Added CISA KEV aggregate counts through CISA's official GitHub data mirror (https://github.com/cisagov/kev-data; schema at https://github.com/cisagov/kev-data/blob/develop/known_exploited_vulnerabilities_schema.json). Counts refer to catalog entries, not live attacks. Explicit collection, bounded response, no individual exploit details stored, two backend tests passed. Live and Windows CI pending.
- Added Windows Qt regression for public intelligence permission gating, per-provider cooldown, retained successful observations and clearing failed results without fabricated counts. Local syntax checks passed; full desktop test pending CI.
- Added source-filtered local observation history and functional tabs for collection/history/research. Three OSIRIS backend tests passed; dedicated desktop history test pending. No live coverage is implied by stored snapshots.
- Historical research benchmark now uses chronological fitting, calibration and untouched holdout with boundary purges; shows training/holdout Pearson correlation, calibrated empirical error bounds and actual observed coverage. Four backend tests passed, including holdout mutation isolation and minimum-size constant return. Dedicated UI test pending; statistical inference, nonstationarity and real future performance not guaranteed.
- Added portfolio concentration diagnostics by recorded symbol/type, largest instrument weight and HHI, plus user-defined asset-type price shock scenarios. No correlations, volatility, underlying fund look-through, exchange-rate exposures or live risk measures are claimed. Two backend tests passed; UI test pending.
- Windows run 52010425285 failed with a native access violation during MainWindow construction in the privacy-lock test, after intelligence history added. Earlier 52010347323 passed. Added one session-scoped Qt application and deterministic disposal of top-level test widgets/timers, avoiding repeated creation/destruction of native application instances. This is a suspected lifecycle mitigation; root cause and latest full CI not yet verified. No tests removed or skipped by the change.
- The later forecasting commit's build 52010536061 reproduced the same native access violation in MainWindow stack insertion, so treated it as an app-layout regression as well as test lifecycle risk. Switched the newly grouped Global Intelligence tabs to native QTabWidget rather than the Python-overridden adaptive size-hint class. Existing other tabs unchanged; Windows CI must confirm whether this eliminates the crash.
- Recorded Windows verification: 52009934876 (144 passed, net-worth UI), 52010053991 (147, USGS adapter), 52010199348 (149, stored intelligence briefing) and 52010347323 (152, public feed permissions and failure test). Public run 52010301081 successfully fetched live CISA catalog and USGS feeds. Marked manual combined net worth and stored intelligence briefing as checked; broad real-world capability stages remain open. Current local suite after forecast/risk additions: 115 tests executed, one expected platform skip; 25 modules require additional test/UI dependencies. Latest Windows lifecycle and layout retests pending.
- Windows runs 52010623018, 52010725062 and 52010776754 failed; the latter two still report the identical native stack-insertion access violation despite shared QApplication and native tab sizing. Reverted Global Intelligence to the last verified embedded public-feed/forecast structure (the history viewer now opens lazily in a bounded dialog, preserving source filtering). Forecast calibration and risk work retained; full run pending. No claim that the crash is fixed yet.
- Removed custom Python tuple payloads from QComboBox native item data in the new history viewer, using a Python-owned index/source list instead. This avoids cross-language object lifetime risk. Added diagnostic-only isolated privacy window test after failed full CI (original build remains failed); helps distinguish fresh-process app crash from cumulative test interaction. Latest full verification pending.
- Restoring the original Global Intelligence window with lazy history (52010964313) passed automated Windows tests, desktop smoke and UI render; package/install smoke still running at time of writing. Added separate actual hosted OSIRIS endpoint smoke for stats/commercial/maritime alongside public-feed checks: only aggregate schema counts and availability logged, no individual data. This does not establish completeness, licensing or economic validity. Run pending.
- Added actual loopback HTTP transport integration test with ephemeral fixture server: verified aggregate schema, no Authorization header, malformed JSON failure and HTTP 503 failure without fabricated results. Four OSIRIS backend tests passed. This verifies the local transport, not a running actual OSIRIS installation.
- Added session notification history (bounded to 100, newest first, clear action, no disk writes), accessible via on-demand dashboard dialog; lock now clears status messages and prevents notifications from displaying until unlocked. One backend test passed; strengthened existing Windows privacy regression for suppression and restoration. Full notification and native tray validation remain open.
- Windows [52010964313](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52010964313) completed successfully: 160 automated tests, source desktop smoke, UI render, packaged application smoke and user-level installation/uninstallation. Restoring the original Global Intelligence layout with lazy history eliminated the reproduced failure in this run; later selector/notification builds still pending. Marked verified empirical forecast calibration, descriptive diversification and hypothetical portfolio impact stages checked; full financial risk assessment remains open.
- Actual public [52011238236](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52011238236) verified all hosted OSIRIS aggregate endpoints (four statistics metrics, one commercial metric, two maritime metrics) plus USGS/CISA. Marked hosted OSIRIS support checked. No claim of complete coverage, reliability or self-hosted actual instance verification. Updated source docs, README and roadmap accordingly.
- Added historical alternate-data/market-price alignment from a selected recorded metric/source and user-supplied price CSV. Uses retrieval availability (not merely provider event time), rejects future/mismatched/ambiguous observations, caps lag and preserves source/provider provenance. User explicitly chooses a new output file; no overwrite. Two backend tests passed, including strict no-lookahead and importing resulting CSV into existing benchmark. Dedicated Qt flow test pending.
- Added dedicated desktop regression for the historical-price alignment workflow, asserting future counts are excluded, actual output is consumable by the forecasting benchmark and an existing file is preserved. Local syntax checks passed; Windows verification pending.
- Added read-only public Coinbase Exchange cryptocurrency last-trade snapshot flow: explicitly selected crypto holding, external opt-in, separate fetch and apply, fixed public HTTPS pair, bounded response and timestamp validation, stale save refusal, preserved valuation provenance/history. No holdings amounts, API keys, trading, or accounts are sent. Source official endpoint https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-ticker; public market data terms apply. Two quote backend tests and three existing investment tests passed; actual BTC-USD smoke and dedicated Qt regression pending. Other asset classes and continuous quote updates remain open.
- Added bounded Coinbase public historical candles (seven days, hourly, up to 168 completed periods) and explicit safe CSV export for alignment. Timestamps use candle end, gaps not imputed, historical revisions possible. Four market backend tests passed, including sorting, future/hour boundaries, duplicate rejection, consent and non-overwriting export; dedicated Qt and actual public historical endpoint smoke pending. Actual public BTC-USD snapshot smoke 52011808501 succeeded.
- Windows 52011266358 passed 161 tests including real loopback fixture, 52011373206 and 52011440172 passed 162 tests incl. notification history/lock suppression, and 52011605717 passed 165 including historical research alignment Qt export; packaged/installation smoke passed in these runs. Checked local notification system and timestamp alignment. Latest market-quote Windows run 52011808530 has passed automated tests/source smoke but packaging is in progress. Market price source docs updated; historical endpoint/run still pending.
- Public 52011975573 passed all live endpoint checks including current Coinbase BTC-USD snapshot and completed hourly candles (actual public provider, not fixture). Updated market-data docs. Added actual Open-Meteo weather-schema smoke at fixed non-personal test coordinates 0,0, with no user location transmitted. Weather live run pending; does not establish forecast accuracy or severe-weather coverage.
- Added GDACS public multi-hazard event list integration with source attribution, duplicate event/episode handling, bounded max-100 feed, cyclone/flood/wildfire/earthquake/volcano/drought and orange/red aggregate counts. Counts describe returned events, not comprehensive active global hazards or emergency warnings. Official API quick start https://www.gdacs.org/Documents/2025/GDACS_API_quickstart_v2.pdf; terms https://www.gdacs.org/documents/2025/GDACS_Terms_of_use_Mar_25.pdf. Two parser/transport tests passed; actual live endpoint and Windows CI pending.
- Actual public GDACS and Open-Meteo schema verification passed in 52012251016. Updated authoritative source docs, README and desktop consent/aggregate retention regression. Added AGENTS conventions for separate actual provider smoke, historical provenance and Qt lifecycle. Market Windows 52011808530 passed 168 tests; 52011975597 completed 171 tests, including public hourly export workflow and packaging/installation smoke. GDACS desktop verification pending.
- Added opt-in microphone enumeration using optional sounddevice (no stream), input-format capability checks and choice of default/specific device; recording status only changes when the stream actually opens through a thread-safe queue, stop reports stopping. One device-enumeration fixture test and two existing voice backend tests passed. Dedicated Qt selected-device/no-capture test queued. Actual microphones, optional packages and real recognition/speech remain physical-machine dependent.
- Added speech state display from native engine signals, separate from recording status. Workspace privacy lock now cancels local audio recognition, stops speech and disables voice actions until unlocked (no automatic resumption). Dedicated Qt fake-engine and privacy-lock regressions expanded; local syntax passed, Windows verification pending. Actual SAPI engine speech quality and physical cancellation timing remain unverified.
- Added in-window push-to-talk mode using explicit press/release, bounded existing 15-second capture and cancellation (no global hotkey or always-on microphone). Dedicated Qt release/cancellation regression queued; local syntax passed. Physical latency and actual model performance remain unverified.
- Added manual local AI voice-question/answer handoff: approved voice text can submit to selected local Ollama model only after local-consent/availability checks; busy or existing draft is preserved. Latest completed local response can be loaded for review and explicit speech. No continuous listening, automatic playback or cloud submission. Dedicated Qt handoff regression queued; actual local inference remains dependent on installed model.
