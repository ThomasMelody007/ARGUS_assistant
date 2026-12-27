# ARGUS ecosystem integration

ARGUS System v1.0.1 exposes a manual telemetry JSON export containing system, hardware and FPS objects. The current Assistant imports CPU and RAM aggregates only and discards identifiers. Select the JSON you exported from the application's Settings page.

The current reviewed Sentinel README describes local ARP-cache data; Performance stores its data in the browser and exports backups; Identity exports redacted inventory snapshots. None of these READMEs establish a shared live Assistant API. Vision repository access/schema was not verified. No live connections to those applications are claimed.

Proposed adapter protocol: an explicitly user-selected JSON file with schema "argus.snapshot.v1", application, timezone-aware timestamp and a metrics object containing allowlisted numeric aggregates. Example:

```json
{"schema":"argus.snapshot.v1","application":"ARGUS Performance","timestamp":"2026-12-26T10:00:00Z","metrics":{"weekly_running_km":12.5,"sessions":3}}
```

This is a documented interchange contract, not evidence that external apps produce it. External adapters must be implemented and verified separately. Do not include secrets, identifiers, health details or private raw records in the protocol. Live API connections require authentication, explicit permissions and actual end-to-end checks.

## Local dashboard

Select a partner and import its JSON file. Import is read-only, limited to 5 MiB, and rejects network/reparse paths, mismatched schemas, invalid times and unsupported metrics. Invalid metric values are omitted rather than displayed as zero. Source time and local import time are distinct; future source times are marked as clock mismatches.

- **Retain / replace latest:** requires approval and stores only the cleaned aggregate snapshot in the encrypted local integration database, replacing the preceding saved import for that partner. The vault key is separate from the database backup.
- **View saved dashboard:** requires approval and reports all supported partners, including those with no saved data. Imported records remain unverified, never live.
- **Remove selected partner:** removes the saved record after explicit approval.
- **Prepare local AI draft:** gated by saved-record permission and individual review. It copies aggregate metrics and source times into an unsent prompt; it does not contact another application or AI provider.
- **Briefing:** include the saved partner metrics for a single manually approved briefing. Scheduled runs never read this vault.

The Assistant's side of the file protocol is implemented. Actual partner-side exports, live availability, authenticated communication and alerts remain separate work.

## Existing partner export adapters

- **ARGUS Identity:** select a Windows inventory JSON snapshot (not a Demo or
  Synthetic source). The adapter recognizes the existing
  `argus-inventory-snapshot` schema 1, uses only its field-entry count and
  creation time, and discards all identifiers, values, key IDs and tokens.
  The count represents inventory fields, not devices. Source inspected:
  [identity.py](https://github.com/ThomasMelody007/ARGUS_Identity/blob/main/identity.py)
  (blob 5857a12176ca449f47fa55cf998039dc44cc8980).
- **ARGUS Performance:** choose a device-local full backup (format
  `ARGUS Performance backup`, version 1). Read only the three device
  workout/legacy running/rowing lists; apply the app's legacy deduplication
  tolerance (10 seconds and 0.05 km) and calculate totals from the Monday
  of the UTC import date through that date, using the stored calendar
  dates. Import date is not backup creation time. Account-specific cloud
  records, other backup fields and individual activity details are excluded.
  Missing lists are not proof of no workouts in other accounts. Source:
  [app.js](https://github.com/ThomasMelody007/ARGUS_Performance/blob/main/app.js)
  (blob bb4f061f53d5b7ecd58bc4e4df3db82e3794215b).

These are actual source-schema adapters checked with synthetic records, not
live feeds or verified user's personal exports.
