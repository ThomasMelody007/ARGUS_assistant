# ARGUS Assistant

**Your personal intelligence system.** A privacy-oriented Windows desktop
assistant, built in Python and PySide6 for the ARGUS ecosystem.

> Development preview (v0.1.0). Many local workflows are implemented and tested;
> the complete specification is not yet delivered. Public and commercial API
> access, physical hardware, security and release gates remain open.

## Getting started on Windows

1. Install 64-bit Python 3.11 (recommended; 3.12–3.14 also detected). Git is optional for downloaded ZIPs.
2. Clone this repository or download its ZIP and **extract the complete folder** before opening any batch file.
3. Double-click `INSTALL.bat` to create a local virtual environment and install
   dependencies.
4. Double-click `RUN.bat` to start the app. If the environment is missing or incomplete, Run automatically starts installation/repair.
5. For a development executable, use `BUILD.bat` and find the application
   folder under `dist/ARGUS-Assistant/`. The folder must remain intact.
6. For a clean Git checkout, `UPDATE.bat` performs a fast-forward pull and
   dependency refresh. Back up your data first; updating is not a release-grade
   auto-updater.

Successful [Windows Actions runs](https://github.com/ThomasMelody007/ARGUS_assistant/actions)
produce an ARGUS-Assistant-Windows artifact containing the development executable.
The build also includes optional user-level PowerShell installation/removal scripts. They are development tooling, not a signed MSI or stable release. See [installation](docs/install.md).

## Current preview capabilities

| Section | What is implemented |
| --- | --- |
| AI Chat | Local Ollama discovery/streaming, opt-in task-based routing, encrypted local archives, optional single-prompt cloud and explicit local context |
| Voice | Optional Vosk WAV transcription/recording, Windows SAPI speech and manual handoff |
| Dashboard/System | Themes, quick access, live system CPU/RAM/storage/network metrics and NVIDIA telemetry and native DXGI adapter inventory; approved Windows utilities, user-selected application launches, guarded close requests, native Settings shortcuts, explicitly approved existing Windows power plan selection, optional physical endpoint volume controls, process listing and scoped file actions |
| Email | Encrypted local draft editor, selected local EML plaintext preview and reviewed local AI summary/reply prompt handoff; no mailbox, remote images, attachment extraction or sending |
| Calendar/Tasks | Encrypted events, weekly timetable, tasks, university assignments, personal goals, notes, daily habits, one-day manual and imported multi-day all-day events, bounded timed/date-only ICS daily/weekly and date-based monthly/yearly and monthly ordinal-weekday recurrence import, opt-in task reminders and encrypted one-time/weekly in-app alarms (while running), session notifications and persistent quiet mode |
| Daily Briefing | Local calendar, timetable, due tasks/assignments and system summary; approved recent weather and manual finance summaries; optional last-stored intelligence counts and economic releases; daily generation while app stays open; explicitly saved encrypted history; local weekly review with opt-in Sunday evening schedule |
| Memory | Encrypted user-managed records, keyword search, live-verified local embeddings with opt-in encrypted vector index, independent settings permissions for new local memory embeddings and saved-context drafts, explicit typed response preferences and selected saved goal/calendar/task/assignment/routine local draft handoff, explicitly approved minimal project snapshots, edit, export and deletion |
| Finance | Encrypted manual accounts, CSV transaction imports, balances, monthly spending, budgets, saving goals, estimated recurring outflows, opt-in categorisation, unusual payment review, recorded cash flow, approved anonymous aggregate local-AI drafts and combined valuation snapshots |
| Investments | Manual holdings, manual or explicitly saved public crypto quotes, valuations, P&L, watchlists, dividends, manual price history, currency-separated recorded asset allocation chart and explicit encrypted valuation history, approved aggregate local-AI drafts, mathematical projections, descriptive concentration and hypothetical asset-type price changes |
| Research | Selected-file PDF/Word/Excel/text extraction, cited evidence reports and explicitly saved encrypted local evidence history, source-date metadata review and exact input SHA-256, local embeddings, optional public web research and local summary drafts |
| Coding | Read-only bounded source inventory, static Python analysis, local project/environment overview, confirmed new Python starter creation, local AI coding drafts, read-only local Git status/recent commit history/public and authorized GitHub metadata, approved trusted-project unittest/pytest execution |
| Global Intelligence | OSIRIS aggregate API adapter, USGS earthquake, GDACS multi-hazard and CISA KEV public aggregate feeds, attributed Met Office warning RSS and NOAA observed planetary Kp, source-filtered observation history dialog, external map link, official UK ONS economic release snapshots and historical CSV alignment/export and forecast benchmark with empirical calibration, anomaly and aligned market-return correlation research, and opt-in encrypted historical benchmark summaries |
| Integrations | ARGUS System telemetry export import; proposed aggregate schemas for other ARGUS products |
| Agents/Automations | Fixed local summaries including saved evidence, historical benchmark and defensive CISA catalog, deterministic specialist suggestions, individual sensitive-action consent, allowlisted daily system summary |
| Skills Marketplace | Local declarative manifest installation/removal; no downloaded executable extensions |
| Settings | Theme, card visibility, provider privacy gate, optional screen-privacy PIN, local activity and private backup export, verification and recovery extraction to a new folder |

## If installation or launch fails

The updated batch files keep the window open on errors and show the failing step. If the Windows Python install manager reports a missing runtime, open Command Prompt and run `py install 3.11`, then run INSTALL.bat again.
Installation details are written to `.argus-logs/install.log`; application startup output is written to `.argus-logs/run.log`. These are in your extracted project folder and may include private local paths.
If you need a Python-free launch, download the `ARGUS-Assistant-Windows` artifact from a successful [Windows build](https://github.com/ThomasMelody007/ARGUS_assistant/actions/workflows/ci.yml), extract the entire artifact and open `ARGUS-Assistant.exe` alongside its `_internal` directory.

## Optional services

- **Ollama:** install Ollama separately, disable its cloud features and install a
  local model suited to your detected hardware. See [Local AI](docs/local-ai.md).
- **Cloud AI (OpenAI or Claude):** choose the provider, supply your own API credentials and exact model ID. Claude requires a workspace-scoped developer API key; organisation-scoped keys requiring a separate workspace header are not supported. Each provider has its own Windows Credential Manager entry, and every prompt requires confirmation. Claude transport is fixture-tested only; actual API credentials and live verification are still required. See [Claude API documentation](https://platform.claude.com/docs/en/api/overview).
  Enable optional external providers in Settings first. Every prompt requires explicit approval. API usage may incur separate costs.
  See [Cloud AI](docs/cloud-ai.md).
- **GitHub:** public repository metadata works without a token; optional read-only authorized metadata uses a user-supplied fine-grained token in Windows Credential Manager. See [GitHub integration](docs/github-integration.md). Private live access remains unverified.
- **Voice:** optional dependencies and an offline Vosk model are required for
  recording/transcription. Real audio devices and speech recognition accuracy
  need physical-device verification.
- **OSIRIS:** the preview consumes aggregate API responses and opens the external
  map. Hosted requests require optional external providers to be enabled. Hosted OSIRIS stats, commercial aviation and maritime access passed actual public smoke tests; self-hosted instance, licensing, data coverage and full reliability remain unverified.
- **Public intelligence:** USGS, GDACS and CISA public feed smoke tests passed against actual services. Collection requires enabling external connections and clicking the corresponding button; neither needs an API key. See [source details](docs/osiris.md). Met Office and NOAA SWPC also passed actual public schema checks; see [weather intelligence](docs/weather-intelligence.md) for consent, attribution and limitations.
- **Banking/brokerage:** no live bank or broker accounts are connected. Accounts, quantities and transaction records are manual/imported. Optional public cryptocurrency last-trade snapshots and completed hourly history use Coinbase Exchange without account access. See [public market prices](docs/market-data.md). No trades or transactions are executed.

## Coding and historical research boundaries

- The test runner executes real trusted project code with your user permissions. It is not a sandbox. Review the exact command, choose an interpreter with dependencies installed and approve each run. It limits wait time and captured output; tests can still modify files or use the network.
- Coding drafts are sent only when you choose Send in Local AI. Model output is not automatically executed, installed or written to files. A network-isolated smoke verifies inference, not coding accuracy.
- Historical benchmarks and correlations are descriptive research. They use user-supplied dated observations and do not predict guaranteed returns or execute trades. Source-date review uses file metadata, not proof of publication or factual reliability.

## Data and privacy

Data is kept under `%LOCALAPPDATA%\ARGUS Assistant`. Personal record encryption
keys and API credentials use Windows Credential Manager. Do not delete vault
keys if you need encrypted records. Explicit plaintext exports and backup ZIPs
should be kept private. See [backup and recovery](docs/backup.md) and the
[security review](docs/security.md) for limitations.

## Development and verification

```bat
.venv\Scripts\python.exe -m pytest -q
RUN.bat --smoke-test
BUILD.bat
```

- [Specification](SPECIFICATION.md) — full product requirements
- [Roadmap](ROADMAP.md) — milestones and verified checkboxes
- [Progress](PROGRESS.md) — current implementation and open verification gates
- [Changelog](CHANGELOG.md) — incremental changes
- [Agent instructions](AGENTS.md) — workflow and security requirements
- [Architecture](docs/architecture.md)
- [Integrations](docs/integrations.md)
- [Skills](docs/skills.md)

The automated Windows workflow renders empty UI screenshots, installs dependencies, runs regression tests,
launches the Qt UI offscreen, builds a Windows executable, launches the packaged
executable and saves the artifact. The latest workflow also checks temporary user-level installation and removal. This is not equivalent to full physical
hardware, external account or production-security verification.

Latest verified test and dependency-scan results are in [PROGRESS.md](PROGRESS.md).

### Optional camera stills

Enable **Allow individually approved camera stills** in Settings (off by default). In Voice Assistant, open **Local camera / image intelligence** and select **Capture one approved camera still**, detect devices, choose a camera, then approve one still (15-second timeout). Camera access depends on Windows permissions and hardware. ARGUS does not save the captured image to disk, record audio/video or send it automatically. Review the memory-only image and separately approve local Ollama inference if desired. The preview is not proof of physical camera compatibility; actual hardware acceptance is pending.

### Authorised bank preview

Optional read-only TrueLayer Data v3 balance preview is available from Finance; see [setup and limitations](docs/banking.md). Sandbox is the default; no banking credentials are bundled, and no payments or automatic reconciliation are enabled.
