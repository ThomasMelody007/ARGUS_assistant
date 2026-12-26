# Local backup preview

The backup function copies the known SQLite databases using SQLite's consistent
backup mechanism and creates a new ZIP. It excludes application logs, ordinary
files, AI model files and all Windows Credential Manager secrets. Personal
records remain encrypted; settings and OSIRIS counts are not encrypted. The ZIP
is not itself encrypted, so keep it private. Each database is copied independently.

Recovery is currently manual and intended only for the same Windows account
with the original credential-vault keys still present. Close ARGUS completely
before recovery, keep a separate copy of the current workspace, inspect the ZIP
manifest and copy only the listed databases to the workspace. Never replace or
delete the original vault keys. If those keys are lost, encrypted records cannot
be recovered through this backup. Automated recovery, cross-device migration
and comprehensive recovery validation are not yet implemented.
