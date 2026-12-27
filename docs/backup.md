# Local backup preview

The backup function copies the known SQLite databases using SQLite's consistent
backup mechanism and creates a new ZIP. It excludes application logs, ordinary
files, AI model files and all Windows Credential Manager secrets. Personal
records remain encrypted; settings and OSIRIS counts are not encrypted. The ZIP
is not itself encrypted, so keep it private. Each database is copied independently.

Recovery is currently manual and intended only for the same Windows account
with the original credential-vault keys still present. Close ARGUS completely
before recovery, keep a separate copy of the current workspace, use Settings → Extract verified recovery to new folder, then inspect the extracted
databases before copying only the listed databases to the workspace. Never replace or
delete the original vault keys. If those keys are lost, encrypted records cannot
be recovered through this backup. Automatic replacement of active data, cross-device migration
and comprehensive recovery validation are not yet implemented.

Settings includes Verify existing backup. This verifies the archive manifest,
allowed database filenames and SQLite consistency in a temporary directory,
without overwriting the current workspace. It does not prove the original
credential-vault keys are available. A test recovers encrypted records using
the original fixture key and confirms recovery fails without that key.

Recovery extraction always creates a new directory and refuses an existing one.
It verifies the archive and SQLite consistency before extraction. The active workspace
is never modified. A failed disk operation may leave a partial new folder; inspect it
and do not use it as a complete recovery. Verification is not authentication of the
archive or proof that encryption keys are still available.

## Password-encrypted backups

Settings also offers **Create password-encrypted backup** (.argusbackup). This adds AES-256-GCM authenticated encryption to the complete ZIP, with a random salt and nonce and a scrypt-derived key. A 12–256 character passphrase is required; use a strong unique passphrase. The compressed archive is limited to 128 MiB, and temporary local ZIP copies exist during creation or authenticated recovery and are removed afterwards (not guaranteed forensic deletion). Wrong passphrases and tampered files are rejected before parsing or extracting the ZIP. Existing files are never overwritten. Original Windows Credential Manager keys are still excluded and needed for personal-record recovery; the passphrase does not replace them. Both backup formats remain supported.

## Verify original local keys without restoring

**Check backup against original vault keys** authenticates recognised encrypted record tables against the existing local Windows Credential Manager keys. It reports per-database status and record counts only, creates no keys, changes no active data, and never displays or exports plaintext. Missing keys, wrong keys, unavailable schemas and verification limits are distinct results. For each database the check is bounded to 5,000 records, 16 MiB per ciphertext and 128 MiB aggregate; reaching a bound reports partial verification. A successful authentication check is not a full restore or migration test. This feature supports both backup formats.
