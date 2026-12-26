# Architecture

The Windows desktop shell uses PySide6. Domain modules must remain usable without a GUI.
`Runtime` owns application configuration and a bounded worker pool. Never perform slow network or disk work in a Qt event handler; send results back using Qt signals or poll completed futures from a timer.

Data flows: interface → explicit application service → permission check → domain operation → local storage or approved adapter. Provider output (including AI output) is untrusted data, not permission to execute action. Credentials use OS-backed storage; never persist secrets in preferences. SQLite schema changes use transactional migrations with a version check. The current settings database is not suitable for financial or sensitive memory content; encrypted storage is a separate milestone.

No integrations or agents may grant their own permissions. External data needs timestamps, sources, and clear unavailable states. Financial access is read-only, and forecasts are research outputs with uncertainty.

Testing: unit tests exercise domain code; Windows CI runs tests, an offscreen Qt startup test and builds the executable. Hardware and live service checks must be reported separately.
