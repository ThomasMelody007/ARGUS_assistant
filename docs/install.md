# Windows installation and distribution

The GitHub Actions development artifact contains the complete PyInstaller
application directory. Extract the entire artifact before launching the EXE.

For a user-level installation, execute the included Install-ARGUS.ps1 from an
approved PowerShell session. It copies the program to
`%LOCALAPPDATA%\Programs\ARGUS-Assistant` and optionally creates a Start Menu
shortcut. No administrator privileges are intended. It refuses to overwrite a
previous installation; this avoids accidental replacement of existing files.

To remove the program, close ARGUS and run Uninstall-ARGUS.ps1 from the extracted
original artifact. It requires a matching installation marker and confirmation.
The application data directory and Windows Credential Manager records are kept,
so your encrypted data survives removal. Keep the original vault keys for
recovery. Core user data backup instructions are in backup.md.

The scripts accept a temporary destination root and a no-shortcut switch for
automated testing. CI now exercises installation, launch and removal in its
temporary directory. This is not an MSI or signed installer, and execution
policy, Windows version, antivirus and real-world shortcut behaviour still
require physical-device testing. Do not bypass organisational security policy.

## Source installation troubleshooting

Extract the complete repository ZIP into a writable local directory. Running a
single batch file directly from the Windows ZIP preview cannot find the other
source files. INSTALL.bat locates 64-bit Python 3.11–3.14 via PATH or the Python
launcher; 3.11 is recommended. With the modern Python install manager, if no supported runtime is present run `py install 3.11` in Command Prompt. It preserves an incomplete `.venv` under a new
`.venv-broken-*` directory, and RUN.bat automatically installs/repairs an
incomplete source environment. It may need internet access for dependencies.

Double-clicked batch files pause on failure. Install diagnostics are in
`.argus-logs/install.log`; desktop startup output is in `.argus-logs/run.log`.
The application also writes its metadata log in the local ARGUS data directory.
Logs may contain private machine paths; redact these before sharing. No local
ARGUS database or vault key is removed during environment repair.
