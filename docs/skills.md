# Declarative skills (preview)

ARGUS supports a deliberately small, versioned JSON format. The only current
action is the read-only System monitoring summary. No Python, shell commands,
URLs, paths, dependencies, network requests, or sensitive actions are accepted.
A manifest is data, not executable code.

```json
{"name":"Daily system check","action":"System monitoring","version":1}
```

This is a local extension catalogue foundation, not a community marketplace
or sandbox for untrusted Python. Those require independent isolation and review.
