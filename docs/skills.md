# Declarative skills (preview)

ARGUS supports a deliberately small, versioned JSON format. Version 1 supports a single read-only summary; version 2 supports a bounded list. No Python, shell commands,
URLs, paths, dependencies, network requests, or sensitive actions are accepted.
A manifest is data, not executable code.

```json
{"name":"Daily system check","action":"System monitoring","version":1}
```

This is a local extension catalogue foundation, not a community marketplace
or sandbox for untrusted Python. Those require independent isolation and review.

## Version 2 custom workflows

The local builder accepts one to three distinct read-only steps. Approved actions
are System monitoring, Cached global intelligence, and Defensive cyber catalog.
The latter two read existing public aggregate observations; they do not collect
data or contact the internet.

```json
{"name":"Daily review","actions":["System monitoring","Cached global intelligence","Defensive cyber catalog"],"version":2}
```

Use the builder or select a bundled workflow, review the permitted actions,
and confirm installation. Importing a new manifest replaces the installed
workflow and disables its schedule atomically. Version 1 manifests still work.
Run on demand or explicitly enable the daily schedule while ARGUS is open.
Each step's local read-only permission is checked at runtime before any step
runs. External or sensitive actions, code, dependencies and duplicate steps
are rejected. Cancellation discards pending results; it does not forcibly
interrupt an already executing trusted local action.
