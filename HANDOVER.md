# ARGUS Assistant — development handover

**Repository:** https://github.com/ThomasMelody007/ARGUS_assistant
**Branch:** main
**Product:** ARGUS Assistant — Your personal intelligence system.
**Owner:** Thomas Melody / ARGUS Intelligence.
**Version:** v0.1.0 development preview; stable v1.0.0 is not yet verified.

## Resume without rebuilding

Read `AGENTS.md`, `SPECIFICATION.md`, `ROADMAP.md`, `PROGRESS.md`, `CHANGELOG.md` and `docs/progress-history.md` before edits. Use the latest main branch and current CI runs, not stale chat messages or the commit named below. All original requirements remain in the specification/roadmap. Preserve working features and existing local data. Windows/Python/PySide6 desktop architecture is deliberate; do not switch to a web app or Electron. Maintain INSTALL.bat, RUN.bat, BUILD.bat, UPDATE.bat, portable EXE and user-level installer.

Owner preferences: keep working through successive milestones; routine commits are approved; use multiple meaningful incremental commits, no force-push, no unnecessary permission pauses. Prioritise functionality, then original futuristic visual polish, then consolidated testing. Use light targeted backend tests and compileall during implementation; Windows GitHub Actions performs Qt regression and packaging. Do not turn off tests or falsely mark pending builds complete. The owner will test physical hardware later. If a platform limit ends a session, commit a precise checkpoint in PROGRESS.md and resume the next unfinished task.

## Verified checkpoint (2026-12-27)

- Windows [52187746179](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52187746179), commit **4bfac65**: **372 automated tests passed**, including ECB local dated cross-rate preview and full native/packaged/install checks.
- Earlier Windows [52187432311](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52187432311), commit **adbac04**: **368 tests passed**, separate native and complete packaged/install checks passed, including account discovery and voice serialization. Public [52187746243](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52187746243) all 13 jobs passed, including 64 actual ECB rate days.
- Earlier Windows [52187041363](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52187041363), commit **9f1c33d**: **365 automated tests passed** and complete native/packaged/install checks passed, including NASA image display and unified map. Public [52187041373](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52187041373) all 12 jobs passed, including actual NASA image data.
- Earlier Windows [52186637873](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52186637873), commit **1b89032**: **360 automated tests passed**, separate native read-only check, source and packaged startup/audio smoke, user-level install/removal and build all succeeded. This includes the startup fix, session intelligence watch, balance preview and privacy-aware briefing changes.
- Public [52185225833](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52185225833), commit **4daf8c4**: all 11 actual public data jobs passed, including CISA remediation and GDACS point geometry, ONS, OSIRIS aggregate, USGS, UK warnings, space weather, news, weather, market data and public GitHub.
- Newer research/coding privacy lock and intelligence layout refinement implemented; Windows regressions pending. Check subsequent workflow runs rather than treating queued CI as success.
- Latest stage count at this checkpoint is 198/368 scoped stages checked, 170 unchecked. This is NOT a percentage of implementation effort or production readiness; read the qualification for each checked stage.

## Architecture / entry points

`src/argus_assistant/ui.py`: MainWindow, sidebar, adaptive tabs, privacy lock, dashboard, navigation, notifications. Lazy dialogs are preferable for additional capabilities; avoid expensive eagerly built pages. `config.py` and `storage.py` handle settings, `security.py` Windows Credential Manager, `memory.py` encrypted records, `runtime.py` and `tasks.py` worker pool. Main private data resides in local SQLite and vault keys, never in Git. See docs/architecture.md and docs/security.md.

- AI: `ai.py`, `chat_ui.py`, `cloud*.py`, `anthropic_cloud.py`, `model_routing.py`, memory/semantic and local vision modules. Local Ollama first, optional cloud explicit. Never execute model output.
- Voice: `voice.py`, `voice_ui.py`, `voice_session_ui.py`, `voice_visual.py`, `camera_ui.py`, `local_vision_ui.py`. Vosk, optional SAPI, bounded wake sessions, per-operation sensor controls. Physical microphone/camera/voice/GPU not verified.
- Productivity: planner, habits, timetable, reminders, routines, briefing, email drafts, Graph metadata. External account authorisation remains pending.
- Finance: ledger, CSV/OFX import, bills, investments, net worth, historical risk, paper replay and projections. `banking_read.py` + dialog implement the first TrueLayer Data v3 read-only authorised balance preview. `docs/banking.md` has protocol and limit details. No real payments, trades or transfers.
- Global intelligence: `osiris.py`, `osiris_ui.py`, USGS and GDACS native map/globe including unified source-separated workspace, archival NASA EPIC viewer, CISA defensive lookup, NOAA, Met Office, ONS, observation history, forecast and research alignment. OSIRIS broader layers are opened in external browser; only approved aggregate read-only counts retained. No fabricated observations, sensitive tracking, attack telemetry claims or forecasts guaranteed.
- Partner integrations: `integrations.py`, `partner_exports.py`, `partner_protocol.py`, `integration_ui.py`; authenticated loopback signed snapshot protocol, fixture partner SDK and actual export schema adapters. Compatible live installations need verification per application.
- Agents/automation: `agents.py`, `agents_ui.py`, `automation.py`, `automation_ui.py`, `skill_catalogue*.py`, `skill_sdk.py`, `sdk/skill-manifest.schema.json`. Fixed trusted read-only declarative extensions; separately approved local synthesis draft, no arbitrary executable third-party skills.
- Security: backup.py, encrypted_backup.py, recovery_audit.py, privacy_inventory.py, privacy_lock.py. Authenticated outer backup encryption, original keys excluded, independent compatibility check, scoped logical deletion and data provenance. No forensic wipe or key migration claim.

## Visual direction

Owner supplied a four-panel design reference: dark premium command-centre dashboard with personal agenda and focus, high-density financial cards and charts, luminous circular voice-status illustration and a rotatable global intelligence view. The current app uses an original navy/teal ARGUS design, branding, live real telemetry, agenda cards, finance metrics, state-driven voice core and native globe. Initial Windows previews downloaded and inspected; compact responsive density changes passed CI. Continue original visual design, not an exact reproduction of another product. Reattach the reference screenshot when transferring chats; it is not required to build the app and is not in the repository.

## Next development path (update as completed)

1. Inspect latest Windows/public CI and fix any regression. Update PROGRESS.md with actual run IDs and counts. Review the unchecked ROADMAP stages by dependency, not just percentage.
2. Banking: TrueLayer Data v3 settled transaction preview/reconciliation (account discovery implemented; use documented async Data API v3 request protocol and confirm the actual result schema before parsing monetary transactions), using official current schema and existing authorised credentials. No automatic import before review; no payment API, no trading. Live account authorisation and eligible provider setup are external requirements.
3. Global intelligence: expand responsibly with public regional/aggregate sources and provenance, improve unified map/filter and timestamp quality, preserve source separation. Additional historical/economic evidence and company/industry exposure should be descriptive and validated, not predictive guarantees.
4. Productivity: actual authorised provider consent/OAuth sign-in, read-only calendar/mail, source freshness; better local reminders/scheduling. Never send mail or mutate external accounts without separate explicit approval.
5. Research/coding: improve bounded local AI synthesis, source-grounded retrieval, project status, safe approved test tools; no arbitrary unreviewed shell execution.
6. Partner ecosystem: actual partner compatibility with existing installations, connection read-only snapshots, explicit consent. Do not change other repositories unrequested.
7. Finish remaining independent UI/feature gaps, profiling, accessibility and final test audit. Review actual images from Windows CI artifact ARGUS-UI-Previews; widgets should be readable and not clip.
8. Release only after honest specification audit and production readiness; keep scope/credential/device blockers explicit, not fake completion.

Current blockers that cannot be solved by fixtures: personal bank/provider tokens, private cloud/GitHub/Graph authorisation, real partner installs, physical microphone/camera/SAPI/GPU/Windows Hello, production signing/security review and actual migration. Do independent development first; do not obtain credentials from chat, commit secrets, bypass consent or claim fixture-only verification as live.

## How to resume in a new ChatGPT account

Connect the same GitHub account and allow repository access. Paste: "Resume ARGUS Assistant at https://github.com/ThomasMelody007/ARGUS_assistant on main. Read HANDOVER.md, AGENTS.md, SPECIFICATION.md, ROADMAP.md, PROGRESS.md, CHANGELOG.md and recent Actions. Continue from latest commit; do not rebuild or repeat already verified work. You have permission for routine incremental commits. Implement outstanding functionality in batches, preserve security and true status, keep documentation current, and do not stop for routine approvals. Use targeted checks and CI, then consolidated verification and original UI polish. Continue until the specification is genuinely completed or remaining requirements are explicitly external dependencies." No credentials or personal data are transferred by this file.
