# Development progress — current checkpoint

**Status:** Active development, development preview v0.1.0 (not v1.0.0).
**Latest verified Windows checkpoint:** [52150011892](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52150011892), commit `7d02a1e` — 311 tests passed and separate packaged smoke test passed; full build job successful. Includes implementation through confirmed bills, Outlook/voice previews and partner/agent/workflow updates. Direct physical or provider credential verification remains open. Later equity, paper replay, benchmark comparisons and GOV.UK filter correction committed but consolidated Windows runs pending. Public smoke [52149603879](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52149603879) passed 9/11; GOV.UK yielded zero results under the original filter (corrected), GDACS timed out (previously verified). No current live success claim for these two jobs.
**Prior verified Windows run:** [52119576570](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52119576570), commit `3582100` — **301 tests passed**, source installation and packaged startup/removal passed. Includes tested memory permissions, monthly/yearly calendar recurrence, all-day import, Claude provider fixture, UTC weather briefing and native read-only power plan query. Actual public feeds [52119402613](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52119402613): all ten jobs passed including updated weather freshness. Actual isolated local model inference passed [52116844492](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52116844492) (nonempty output only, not accuracy). Actual private GitHub and cloud account access require authorised keys; physical audio and power plan switching remain unverified.
**Latest verified dependency scan:** [52014823852](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52014823852) — passed after adding Windows Pycaw; no known vulnerabilities reported. Optional voice dependencies passed 52014823783 (7 tests).
**Visual verification:** actual Windows screenshots showed missing glyphs; bundled Apache-licensed Open Sans fonts corrected that issue. The redesigned dashboard and adaptive chat layout were inspected at 1280×800. Light theme inspected; compact screenshot revealed partially clipped Send controls despite the first geometry assertion passing. Strengthened assertion to the scroll viewport and adjusted label sizing; run 51980465214 passed and the rendered compact screenshot was visually checked. This is offscreen UI validation, not physical accessibility certification.

Full chronological implementation and verification records: [docs/progress-history.md](docs/progress-history.md).

## Working preview and verification boundaries

| Area | Implemented preview | Remaining work |
| --- | --- | --- |
| Foundation | Transactional SQLite, native Windows credentials, worker pool, local metadata logs, tests, source and portable Windows builds, user-level install/removal | Physical deployment, active workspace upgrade/rollback and key recovery |
| UI | Branded dashboard, live CPU/RAM, themes, tabs, quick navigation, shortcuts, tray, session notifications and lock suppression, CI screenshots | Deferred original reference-inspired redesign, responsive/accessibility and physical tray review |
| AI | Hardware recommendations, local Ollama streaming, opt-in task/name routing with hardware headroom, isolated optional OpenAI prompt, encrypted chat archives, explicit local memory context, local embedding ranking | Physical GPU/runtime compatibility and device performance, persistent vector storage |
| Voice | Offline Vosk/WAV, device enumeration and format checks, bounded recording, Windows speech UI; newer privacy, hold-to-talk, local AI handoff and optional installer verified in Windows CI; physical speech remains unverified | Actual microphone/model/SAPI, latency, continuous hands-free flow and packaged optional audio dependencies; new bounded custom wake phrase and lock-discard implementation checked with recognizer/device fixtures, Windows and physical wake acceptance pending; fixed voice-to-utility review and activity animation implemented, Windows UI pending |
| Productivity | Local tasks/events/notes, daily habits, weekly timetable, task reminders, encrypted one-time/weekly routines and opt-in in-app scheduler; timed ICS import with bounded daily/weekly recurrence, assignments, goals, local email drafting and weekly reviews | New Outlook Graph delegated-token read-only metadata preview and per-run briefing implemented (fixture checks only); live credentials, OAuth sign-in and sync, advanced recurrence/override support and live calendar sync, closed-app alarm support, external university/email integration and alarms when app closed |
| Briefing | Local planner/timetable/system, approved weather, manual finance/portfolio, stored global intelligence with age/attribution, encrypted history; configurable sections | New official UK topic headline preview and cached briefing implementation (fixture checked; first actual smoke 52149603879 returned no matching headlines, corrected indexed document types; recheck pending); general media news, London TfL credentialed status preview implemented (fixture checked; actual key pending), wider traffic/routing, live fitness/account data and physical spoken briefing tests |
| Memory | Encrypted CRUD, keyword search, explicit context handoff, on-demand local embeddings | Actual isolated semantic inference and encrypted memory snapshot verified; approved automatic retrieval remains open |
| Finance | Encrypted manual accounts, atomic CSV import, categorisation, budgets/savings, recurring estimates, unusual spending review, cash-flow estimates, combined valuation snapshots | New confirmed local commitment register and manual paid markers (targeted recurrence checks, Windows UI pending); authorised banking, live reconciliation, fraud/bank alerts and full financial assistant |
| Investments | Manual holdings, confirmed public cryptocurrency snapshots, hourly historical prices, recorded valuation/P&L, dividends, watchlist, concentration and scenarios | New Alpha Vantage USD US stock/ETF end-of-day quote implementation (fixture checked; actual key pending), wider markets and continuous freshness, brokerage access, risk analysis beyond recorded concentration |
| Research | Bounded local document discovery/extraction, explicit evidence history, local knowledge search, summary prompt handoff, local embeddings, optional public web-search tab with validated clickable citations | Real model web research, OCR, robust source quality evaluation; new encrypted selected-document embedding cache implemented (targeted tests passed, Windows UI pending); full document indexing remains open |
| Coding | Scoped source inventory/preview, static Python syntax checks and editable local review prompt, read-only Git status, bounded explicitly approved test execution with desktop command review, local Python starter creation | Live private GitHub verification, approved edits, terminal workflows and model-output accuracy, richer environment monitoring |
| Computer | System readings and report export, explicit Windows utility and user-selected executable launch with tracked normal-close requests (native test window verified; selected-app UI CI pending), allowlisted Settings shortcuts, registered application inventory, process list, scoped name search and approved file copying/folder creation plus Windows same-volume move and rename (verified) | Actual utility launches and window closure on physical Windows, direct endpoint volume backend and confirmation UI passed fixtures; packaged read-only import verified; physical audio pending, direct settings changes, additional file controls and process management |
| Global intelligence | Live-verified hosted OSIRIS, USGS, CISA and GDACS aggregates; source-filtered history, public weather, external map, stored briefing; native USGS seismic map and offline basemap implemented (5 targeted backend tests passed; Windows Qt regression pending) | Real self-hosted OSIRIS, broader native layers and reliability/coverage |
| Predictive research | Chronological train/calibration/holdout with purges, baseline comparison, empirical coverage, provenance-preserving price alignment and actual public crypto candle retrieval | Official ONS CPI/GDP live data verified; vintage store, UI and briefing Windows verification passed; broader market/alternative feeds, verified trailing-window anomaly research, new historical-fit explanation and disjoint-window comparison/deterioration review (targeted backend checks, Windows UI pending), stronger forecasting validation, exposure assessment; new next-observation historical paper replay implemented (targeted checks, Windows UI pending) |
| ARGUS ecosystem | Actual ARGUS System export import, proposed aggregate partner schema, new encrypted latest-snapshot dashboard with local AI drafts and manual briefing (targeted backend checks; Windows UI pending) | Live authenticated feeds from System/Sentinel/Vision/Performance/Identity and notifications |
| Agents | Fixed approved specialists, intent suggestions, local cancellation and metadata activity; newly implemented personal overview, fitness snapshot and automation status specialists plus separately approved sequential group reports (targeted backend checks, Windows UI pending) | Broad AI model routing, model-mediated collaboration, other specialist coverage and real external actions |
| Skills | Strict local declarative manifests and opt-in daily automation; newly implemented no-code multi-step builder and bundled local intelligence review (targeted backend checks; Windows UI pending) | External community catalogue and isolated executable extension runtime |
| Security | Default-off provider gate, explicit consent, native key storage, backup verification and staging-folder recovery, screen-privacy PIN, successful dependency scan | Windows Hello, independent review, physical reinstall/key recovery, complete data lifecycle and supply-chain tests |
| Release | CI portable executable, user-level install/remove and verified offscreen previews | Signed production installer, secure updates/rollback, final full spec audit and stable tag |

## Resume next

1. Continue Windows computer control and productivity functionality. Windows model routing and DXGI runs passed. If the executor reconnects, reconcile the local checkout with the current GitHub main before writing; do not overwrite newer remote work.
2. Continue unchecked core functionality: AI/provider model and voice capabilities, computer controls, productivity, independent public intelligence feeds and safe authorised integrations. Original UI redesign deferred until core functionality.
3. Update ROADMAP only for tested scope; current checkpoint is 179 checked of 370 original stages after marking actual document-format extraction, exact-period market correlations, bounded static codebase analysis, project creation, personal preference storage, approved project test execution, historical anomaly detection, live multi-hazard monitoring and tested voice indicators/privacy/detection/push-to-talk controls. Remaining official-provider/hardware credentials and physical acceptance are genuine blockers, not fake complete features.
4. Complete independent implementation and actual Windows verification, then audit specification and roadmap and only publish stable v1.0.0 after release gates pass.

## Verification rules

- Full pytest, Qt, native vault, packaging and install/remove tests run on Windows CI; this Linux scratch environment lacks PySide6, pytest and the latest calendar library. Run short relevant backend/syntax checks before commits; broader consolidated verification is deferred to the functional completion phase per user request.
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
- Added source INSTALL_VOICE.bat for offline voice optional packages, real Vosk/sounddevice import and dependency checks; no model or microphone capture initiated. Dedicated Windows optional-voice workflow exercises actual package install and device enumeration (may be zero inputs on hosted runner), plus fixture/desktop voice tests. Physical model/audio and voice-enabled packaged app remain unverified. Updated voice docs and retained normal installer behavior.
- Windows 52012379806 (173 tests) and 52012487373 (175 tests) completed including GDACS UI regression, device selection/recording-state fixture and packaged/installation smoke. Updated top checkpoint, remaining work and roadmap (natural hazard monitoring, tested aggregate scope only). Latest installed optional voice setup and PTT/lock/handoff tests still pending.
- Windows 52012568996 completed 176 tests and full packaging/installation smoke. Verified local voice state and privacy-lock fixture behavior; checked voice indicators and privacy controls (physical stream/audio acceptance remains open). 152/370 original checklist items checked; 218 open. Latest source state clean, ongoing next runs specified in Resume next.
- Windows 52012646129 completed 177 tests and packaged/install smoke; 52012853407 successfully installed actual optional voice dependencies and performed actual device enumeration without recording, then seven voice regression tests passed. Launcher run 52012853339 completed both Python 3.11 and 3.12. Checked device enumeration and bounded PTT app scope. Physical speaker/mic/model accuracy remains unverified. Current 154/370 checked, 216 open.
- Added isolated actual local Ollama inference smoke, provisioning two small public SmolLM2 quantized models from the official runtime and then starting a fresh network-none container. The application adapter runs inside its isolated network namespace, verifying discovery, actual model switching, streamed nonempty synthetic responses and observed timing; no user data, no cloud/credentials. CI pending. This is a disposable Linux CPU smoke, not physical Windows/GPU testing.

- Verified ONS economics UI/briefing and trailing-window anomalies in Windows 52112113438 (214 tests), 52112239984 (215) and 52112388692 (219). Checked anomaly detection for imported research data only. Test runner now distinguishes empty discovery (unittest and pytest) from successful tests.

- Real local Python 3.12 test revealed empty unittest discovery returns 5, not 0. Corrected status detection; all four runner tests now pass. Previous intermediate commit had the failed regression; correction follows immediately.

- Added fixed Python starter scaffold (app, README, ignore file and executable unittest fixture). Explicit consent and non-overwriting writes; preserves existing paths and retains any partially written new folder for inspection. Two local tests passed including actual generated-project test through approved runner. Desktop flow pending.

- Wired project creation into Coding with an exact four-file preview, default-deny confirmation and automatic local inventory (not test execution). Dedicated Qt regression queued; backend Windows run 52112635785 passed 222 tests including real test processes.

- Windows 52112911014 passed 223 tests including the consent review dialog and actual test-process backend; checked bounded trusted project test execution only. Added explicit typed encrypted preference CRUD using existing atomic memory storage and semantic cache invalidation. Two local tests passed; dedicated UI pending.

- Added lazy personal preference dialog with editable selected values, explicit save/clear, and confirmed local draft handoff. No automatic AI submission or inferred preference creation. Dedicated Qt regression queued.

- Added bounded static project analysis over selected inventory. Counts languages and reports Python syntax issues while showing file/byte omissions. Two real temporary-project backend tests passed, including proof that source is not executed. Desktop report pending.

- Added lazy read-only project overview dialog with background scan and plaintext bounded report; dedicated Qt regression queued. Closing the dialog stops polling, not an already-running bounded read-only scan.

- Full available local unittest collection ran 167 tests (162 passed, 5 expected Windows/dependency skips; 35 dependency-limited modules reserved for CI). Fixed shared passive chat handoff across voice, research, memory, coding and email to preserve an existing different draft, decline while busy or locked and respect prompt bounds. Windows navigation regression expanded.

- Windows 52113097303 (226), 52113185543 (227), 52113290575 (229) and 52113346515 (230) passed full builds, including generated-project test execution, confirmed creation and encrypted preference UI. Marked local starter creation and preference storage checked. Added actual pytest pass/fail/empty subprocess regression for Windows CI (pytest unavailable in scratch).

- Added bounded coding-task prompt construction for five local-model workflows; explicitly treats selected source as data, refuses missing context/overlong prompts, makes no execution or correctness claims. Two prompt tests passed; desktop selector pending.

- Exposed five local-model coding draft workflows via task selector and separate generation action. Dedicated UI regression covers generation and selected source explanation, cancellation and editable handoff. Model output quality and end-to-end coding model acceptance remain open.

- Added bounded Python/Node development-environment manifest/config snapshot. Counts declared entries and records supported version constraints from selected regular files, never prints private registry URLs or env home paths, never runs interpreters. Two local tests passed; UI integration pending.

- Windows 52113426261 (232 tests) and 52113479384 (233) passed static project report backend and UI; checked bounded project indexing/analysis scope, not a full symbol graph. Added development environment snapshot to the report, including new Qt manifest assertion. Pending newer Windows runs.

- Added historical benchmark summary history with exact bytes evaluated (bounded 5 MiB read), source digest, date window, method version and error/calibration metrics. Explicit save/removal, deduplication, 100-record cap, encrypted forecast.db backup coverage, no raw dataset rows or filenames. Local actual file and encryption test passed; UI pending; not future prediction history.

- Wired historical benchmark archive into Research with explicit local save/delete, plaintext summary display and stale-report clearing on a new evaluation. Dedicated Qt regression queued. Future prediction and prospectively evaluated outcomes remain open.

- Windows 52113619905 (233), 52113702811 (234), 52113789993 (236) and 52113842673 (237) passed. Actual pytest pass/fail/empty execution and protected chat draft handoffs verified, as well as coding-task draft UI. Local benchmark history backup/recovery roundtrip test now confirms original vault key is required; failed UI presentation clears any current saveable report.

- Added local document source metadata freshness review, with explicit configurable age thresholds and conflicting/future/missing timestamp detection. Two deterministic tests passed. Metadata is not publication date or reliability certification; independent authorship/content verification remains open. Desktop action pending.

- Added source-date review action to local Research and dedicated Windows desktop regression using actual generated PDF, Word and Excel documents, asserting per-format evidence locations and metadata caveats. Format extraction roadmap stages await this combined desktop run.

- Extended actual network-none local model workflow to send synthetic app-built code-generation and document-summary prompts and require nonempty streamed output. No generated code execution, no private data, no assertions of semantic accuracy. Actual smoke queued.

- Added pairwise historical market return correlation for two selected price CSVs, enforcing timezone-aware chronological data, exact hourly/24-hour boundaries and no gap filling. Two backend tests passed including missing-period exclusion, constant returns, shifted series and insufficient overlap. No predictive or trading claims; UI pending.

- Added lazy market correlation dialog with user-selected price CSVs, hourly/daily cadence, omitted-period counts, and undefined results. Added actual two-file desktop regression and strengthened shared price reader to bound bytes, not just initial size. Windows verification pending.

- Windows 52113984355 (239), 52114121069 (240), 52114196546/52114269903 (241) passed including local environment overview, historical benchmark archive UI and key-dependent backup recovery. Real isolated code/summary inference smoke 52114539159 succeeded (no semantic accuracy assertion). Added dedicated real local evidence history UI save/reload/delete fixture and updated README boundaries.

- Researched official Met Office RSS guidance (https://weather.metoffice.gov.uk/guides/rss), including explicit direct-link and attribution terms. Added fixed UK/Yorkshire HTTPS feed adapter, 512 KiB XML cap, DTD/entity rejection and strict official direct link checks. Two local parser tests passed; actual live feed and attributed display pending. No warning counts or emergency all-clear claims.

- Added lazy attributed Met Office UK warning feed UI with region choice, explicit consent, direct links (no intermediate pages), failure state, retrieval time and no emergency/all-clear claims. Dedicated fixture consent/display test queued; live verification pending.

- Windows 52114466602 (244), 52114630245 (246) and 52114703791 (247) passed actual combined document formats and local market correlation UI. Checked bounded PDF text, Word paragraph/table, Excel cached-value extraction and descriptive correlation (not OCR, full rendering or financial prediction). Met Office live smoke 52114980079 failed initial HTTP 301; added maximum-three official HTTPS-only redirects and cross-domain refusal regression (three local tests pass). Live rerun pending.

- Added NOAA SWPC observed planetary Kp adapter from official source https://www.spaceweather.gov/products/planetary-k-index and https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json (actual schema checked in official JSON). Keeps fractional observed estimates and timestamps, 24 most recent readings, station counts, flags >6h age, no derived emergency or satellite-specific predictions. Two local parser/approval tests passed. Actual public smoke pending. Met Office corrected feed job passed both UK and Yorkshire empty RSS; unrelated Open-Meteo job failed and was individually rerun. Full local suite now 180 tests (174 passed, six skipped), 38 dependency-limited modules.

- Added lazy NOAA SWPC Space Weather UI with exact recent readings, station counts, stale quality, explicit one-time request consent and official source link. Dedicated Qt regression queued. No warning/aurora/site impact inference or automatic network collection.

- Actual public smoke 52115360252 passed all nine jobs (USGS, CISA, OSIRIS, Coinbase, Open-Meteo, GDACS, ONS, Met Office RSS and NOAA SWPC). Met Office live feed contained no entries; nonempty linked display remains fixture-tested only. Windows 52115049466/52115141023 failed because the new UI test attempted to monkeypatch frozen Config instance; corrected both UK/NOAA UI tests to use real SQLite-backed external consent setting (no app gate weakened). Retest queued. Research evidence history passed Windows 52114820796 (248); marked explicit local research history checked.

- Added optional per-run historical benchmark briefing section, separately confirmed and never read in scheduled runs. Shows saved dataset fingerprint, input dates, held-out error/zero baseline and coverage; encrypted storage failure shown and no predictive claims. Backend regression passed; dedicated scheduled/manual UI test pending.

- Added dedicated Qt benchmark-briefing regression using a real generated historical CSV and encrypted saved report; checks scheduled/declined runs do not read credentials, manual approval includes exact source fingerprint and resets checkbox. Windows CI pending.

- Documented provider-specific terms and scope in docs/weather-intelligence.md and README. NOAA actual observed fractional Kp and freshness passed nine-job run 52115360252; Met Office nonempty real warning links remain unverified because live RSS was empty. No emergency monitoring guarantee.

- Expanded fixed local specialist registry with defensive CISA catalog, approved saved local research evidence and historical benchmark summaries. Global snapshot specialist now includes latest per-source counts, not hardcoded OSIRIS-only metrics. Actual local DB regression passes sensitive deny-before-vault, source filtering and deterministic route ambiguity; no new model-driven actions or live network access. Windows CI pending.

- Windows 52115489568 passed 255 tests and packaged/start/install/remove smoke after correcting frozen-config fixtures. Checked scoped official UK severe-weather feed access/viewer, not comprehensive warning coverage. Added actual encrypted research agent UI route/deny/approve regression; registry remains fixed, not autonomous model tool execution.

- Added public read-only GitHub repository metadata adapter using official GET /repos/{owner}/{repo} endpoint and API version 2026-03-10 (https://docs.github.com/en/rest/repos/repos?apiVersion=2026-03-10). Strict direct github.com URL/owner-repo validation, exact returned identity, public-only/no credentials, bounded response. Two local tests pass. Actual public octocat/Hello-World smoke queued; authorized private GitHub authentication and repository mutation remain open.

- Added lazy public GitHub metadata viewer to Git tools, with explicit external consent, exact identity, branch/counts/last push/retrieval and failure state. Dedicated persisted-consent desktop regression queued. No token access, private repositories, cloning or remote mutation.

- Added authorized GitHub repository metadata transport with user-supplied fine-grained PAT, explicit approval, fixed api.github.com GET, no redirects and no token in returned metadata. Local transport test verifies exact host/header, deny-before-network, private visibility and failure handling. Actual private token unavailable; no authentication success claimed. UI vault workflow pending.

- Added separate authorized GitHub dialog with fine-grained token input obscured, explicit vault save/remove, individual request consent and clear public/private visibility. Token never put in result/prompt; actual private repository authentication cannot be verified without authorized user token. Dedicated UI fixture queued.

- Added selected local EML plaintext reader with 2 MiB cap, bounded excerpt, safe header preview, attachment-part counts and reviewed local summary/action-item prompt. Neither HTML nor attachment payloads are rendered/extracted; sender and date headers omitted from prompt. Two real generated-email tests passed. Desktop workflow pending; no live mailbox integration.

- Added lazy local EML reader in Email with background bounded parsing, unverified headers and plaintext display, optional local summary/reply draft and explicit excerpt confirmation. Dedicated real EML UI regression queued. No archive or mailbox connection is created.

- Windows 52115611839 (257), 52115808134 (258), 52115914958 (259), 52116105045 (261) and 52116166831 (262) passed full builds including benchmark briefing, new fixed specialists and public GitHub viewer. Actual unauthenticated GitHub metadata verified in ten-job live runs 52116105012/52116287866. Extended isolated AI smoke using synthetic EML summary prompt, no actual mail data or accuracy assertion.

- Added docs/github-integration.md and README guidance for public and authorized GitHub metadata access, least-privilege selection, credential storage and verification limitations. No user token needed for public provider.

- Strengthened local research provenance: selected regular source files read once under byte cap with size/mtime check, exact SHA-256 of extracted bytes and same-memory parsing of PDF, Word, Excel and text. Evidence report shows digest and authenticity caveat; actual document backend tests passed. No claim of forensic acquisition certification. Windows regression pending.

- Added digest-aware source date review and conflict detection for identical source labels with different input bytes. Actual multi-format Qt test now asserts SHA-256 display; backend source review and extraction regressions passed.

- Local Git history backend: actual temporary repository with 32 commits returns the newest 30, requires explicit approval and leaves HEAD unchanged. Remote protocols and lazy fetch disabled for local Git inspection. Two local tests passed; desktop wiring committed; Windows automated tests and source smoke passed in 52117209656, final packaged build pending.

- Added asynchronous recent local commits view and desktop regression using actual temporary Git repository; Windows automated tests and source smoke succeeded in 52117209656, packaged build pending.

- Persistent quiet mode suppresses new status/tray notifications while preserving session records, live-refreshing viewer and independent lock suppression. Local notification tests passed; desktop consent and popup suppression regression queued. Already displayed OS tray messages cannot be withdrawn by this setting.

- Latest available Linux backend sweep: 185 passed and six platform/dependency skips out of 191 executed. 42 test modules require absent dependencies (including calendar and Qt); the first unfiltered sweep exposed the missing icalendar dependency, not a calendar assertion failure. Windows full suite remains authoritative.

- Saved goal/calendar/task/assignment context backend now emits only selected, typed, minimal fields; notes/IDs omitted, date and recorded progress retained. Actual encrypted fixture tests pass; UI consent wiring pending. Git history Windows packaging passed in 52117209656 (269 tests).

- Added per-entry consent in goal, calendar, task and assignment pages and Windows regressions for declined/approved selected records and unsaved form exclusion; verified in 52117848593.

- Added one-snapshot currency-separated asset type allocation calculations using exact Decimal values and explicit zero-total/unpriced handling; actual encrypted portfolio fixture tests passed, chart UI pending.

- Added currency-separated recorded asset allocation chart in portfolio tracking and actual encrypted-fixture Qt regression (25/75 bars, missing and zero prices). Windows UI verification pending.

- Routine schedule context emits saved one-time UTC or local weekday/time, never notification history. Local encrypted fixture test passed. Windows selection/consent test pending; quiet notification controls and package verified in 271-test build 52117494622.

- Static project overview can save an explicitly named and previewed aggregate snapshot into encrypted Memory; paths, filenames, source text, dependencies and individual issues excluded. Backend tests pass; desktop persistence/denial tests pending.

- Roadmap memory stage 7 checked after 277-test Windows package success: saved personal goals and calendar dates are now explicitly reviewable local AI context. Broader automated retrieval and project/routine workflow verification remain open.

- Portfolio-only encrypted valuation history backend captures one approved holdings snapshot, separate currencies and partial valuation counts. Actual encrypted record tests pass, desktop controls pending; snapshots are not investment returns.

- Added portfolio valuation history dialog with default-decline capture/deletion, selection and partial valuation labels; backend deletion refuses holding IDs, local tests pass. Windows UI regression pending.

- Portfolio history chart uses recent 100 stored snapshots, selected currency, actual timestamp and recorded priced values; missing/unpriced-only currency rows omitted, no interpolation or returns. Backend tests pass; Qt chart/render regression pending.

- Windows packaged build 52118031408 passed 280 tests including routine context approval and actual recorded portfolio allocation chart. Marked allocation chart stage verified (currency-separated recorded values only); project memory and valuation history graph builds still pending.

- Windows package 52118107345 passed 282 tests including actual encrypted minimal project memory approval and routine context. Marked scoped project/routine memory stage checked; automatic project tracking remains unimplemented. Valuation graph builds pending.

- Current local backend sweep: 192 passed and six skips of 198 executed; 44 dependency-limited modules deferred to Windows CI.

- Added validated independent persistent memory permissions for saved-record draft and memory embeddings. Defaults preserve existing individually approved local use; local backend settings test passed. Enforcement wiring pending.

- Memory settings controls and enforcement now distinguish saved-record local drafts from normal coding/voice/research draft handoff, and deny memory embedding source access before approval or processing when disabled. Desktop regressions pending; existing conversations/drafts and vectors are not retroactively erased.

- Date-based monthly and yearly calendar recurrence now supports explicit month days (including negative month-end offsets), true leap-day skipping, COUNT and EXDATE. Actual local recurrence tests pass; icalendar import/dedup Windows tests pending. Completed 284-test valuation graph package confirmed in 52118429266.

- All-day event model stores calendar dates without UTC midnight, supports multi-day exclusive end, briefing date inclusion and selected local AI context. Local actual encrypted record tests pass; import and calendar desktop controls pending.

- Calendar desktop supports manual single-day all-day events and date ranges from non-recurring imported all-day ICS. End date exclusive, no UTC midnight, duplicate UID/date detection. Recurring all-day still unsupported; Windows parser and Qt tests pending.

- Added Claude Messages API transport (2026-10-21) using direct fixed HTTPS endpoint and workspace-scoped developer-key bearer authentication; only manually approved text prompt, bounded response, no tools. Local protocol fixtures pass; UI and real credential-dependent verification pending. Official docs: https://platform.claude.com/docs/en/api/overview and https://platform.claude.com/docs/en/build-with-claude/streaming.

- Optional cloud page now selects OpenAI or Claude, with separate native Credential Manager slots and default-decline confirmation before key retrieval. Provider switching clears key/model/output fields but preserves unsent prompt. Actual API costs/retention apply; Claude UI fixture pending and live verification requires user key.

- Weather model UTC date checked against provider daily date; briefing uses central 30-minute retrieval and bounded model-time freshness gate, rejects future retrieval timestamps and labels source/UTC dates. Actual encrypted calendar, timetable and weather fixture briefing test passes locally. Updated public weather smoke queued.

- Added bounded Windows power-plan discovery and explicit selection backend using fixed documented powercfg operations, GUID validation, stale current-state guard and verification. Local protocol fixtures passed; actual Windows read-only and same-plan no-op queued, physical switching not performed. Official docs: https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options.

- Power plan desktop dialog exposes read-only plan discovery and explicit selection. Implementation-first continuation: user requested fewer repeated test cycles, retain automatic CI and perform consolidated end checks. Local syntax checked; physical change remains unverified.

- Finance and investment pages now prepare user-reviewed local AI aggregate prompts after explicit permission. One-snapshot finance amounts exclude future-dated rows; investment summaries separate currency and unpriced holdings. Implementation checked locally; live model response quality remains unverified.

- Verified checkpoint: Windows package 301 tests passed, public smoke 10 jobs passed. Marked scoped memory permissions, calendar/timetable briefing and weather integration milestones. Latest finance conversational drafts and power plan dialog implementation await automatic CI.
