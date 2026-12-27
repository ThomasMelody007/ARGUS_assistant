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

## Local catalogue and sharing

Browse the bundled manifests and up to 50 locally saved JSON manifest copies
in the skill catalogue. Review the action list before saving or replacing
a same-named copy. Saving a catalogue copy does not activate it or change
its schedule. Activate a selected entry through the existing approval
dialog, which disables the prior schedule. Export a selected manifest to a
new JSON file for sharing; no application state or credentials are included.
Removing a catalogue copy does not uninstall the active workflow. The
catalogue stores only validated manifests in local settings. This is not an
online marketplace and does not execute third-party Python or dependencies.

## Developer SDK (declarative manifests)

The repository contains `sdk/skill-manifest.schema.json` for editor validation. After installing ARGUS, use the same validator as the application:

```powershell
.venv\Scripts\python.exe -m argus_assistant.skill_sdk actions
.venv\Scripts\python.exe -m argus_assistant.skill_sdk create review.json --name "Daily review" --action "System monitoring" --action "Cached global intelligence"
.venv\Scripts\python.exe -m argus_assistant.skill_sdk validate review.json
```

The CLI only creates and validates manifest data; it never installs, schedules or runs an extension. Import and approve within the desktop application. Runtime validation is authoritative, rejects duplicate JSON keys, unknown properties, incompatible versions and disallowed actions. No executable Python plugin SDK is provided.

## Optional detached signature verification

The SDK and local catalogue can verify an Ed25519 signature over the exact JSON manifest bytes. Obtain the **SHA-256 of the raw 32-byte public key** from a separately trusted publisher channel, not from a file shipped alongside an unknown download. The signature is a raw 64-byte Ed25519 signature. Verification checks the exact bytes, expected key fingerprint, strict manifest parser and existing read-only allowlist. It does not establish publisher identity, endorse the extension, or grant activation permission.

```powershell
.venv\Scripts\python.exe -m argus_assistant.skill_sdk verify review.json --signature review.sig --public-key review.pub --fingerprint <trusted-64-hex-fingerprint>
```

Authors can use an independently managed Ed25519 private key to sign the exact UTF-8 file bytes with their signing tool (raw detached signature). Never send or commit the private key. The desktop verifier saves only the reviewed declarative manifest copy after separate confirmation; its signature and provenance are **not** retained, so it is not an automatic update trust chain. Existing unsigned import remains available and is visibly a separate action. No public catalogue distribution, dependencies, code execution or sandbox is implied.
