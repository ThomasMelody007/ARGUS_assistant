# ARGUS ecosystem integration

ARGUS System v1.0.1 exposes a manual telemetry JSON export containing system, hardware and FPS objects. The current Assistant imports CPU and RAM aggregates only and discards identifiers. Select the JSON you exported from the application's Settings page.

The current reviewed Sentinel README describes local ARP-cache data; Performance stores its data in the browser and exports backups; Identity exports redacted inventory snapshots. None of these READMEs establish a shared live Assistant API. Vision repository access/schema was not verified. No live connections to those applications are claimed.

Proposed adapter protocol: an explicitly user-selected JSON file with schema "argus.snapshot.v1", application, timezone-aware timestamp and a metrics object containing allowlisted numeric aggregates. Example:

```json
{"schema":"argus.snapshot.v1","application":"ARGUS Performance","timestamp":"2026-12-26T10:00:00Z","metrics":{"weekly_running_km":12.5,"sessions":3}}
```

This is a documented interchange contract, not evidence that external apps produce it. External adapters must be implemented and verified separately. Do not include secrets, identifiers, health details or private raw records in the protocol. Live API connections require authentication, explicit permissions and actual end-to-end checks.
