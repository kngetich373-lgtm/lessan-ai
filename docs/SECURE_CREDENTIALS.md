# Secure credential storage

Lessan AI stores API credentials in the operating system credential vault through
[Python Keyring](https://keyring.readthedocs.io/). Provider URLs, model metadata,
and Gemini Live voice preferences remain in `config/api_keys.json`; API key
values are not written to that JSON file after a successful migration.

## Supported credential backends

- **Windows:** Windows Credential Manager (the default Windows keyring backend).
- **macOS:** macOS Keychain.
- **Linux/Kali:** Secret Service (for example, GNOME Keyring or KWallet exposed
  through Secret Service). A working user D-Bus session and unlocked keyring
  are required.

Lessan fails closed when a new API key cannot be written to the OS vault. It
shows a settings error rather than silently writing a new key in plaintext.
Non-secret settings can still be saved without a credential backend.

## Existing installations

On first load, Lessan detects legacy API keys in `config/api_keys.json`.
It writes each key to the OS vault first, then atomically replaces the JSON
file with a sanitized version that retains provider settings, imported models,
and voice preferences. If vault migration fails, the original JSON is left
untouched so the only copy of a key is not lost. Configure/unlock the OS vault
and restart Lessan to retry migration.

The old JSON file may contain plaintext API keys until migration succeeds.
Protect the user account and local files accordingly. Do not commit this file
to Git, include it in support bundles, or paste its contents into issue reports.

## Verification

The offline suite covers:
- Legacy top-level and per-provider key migration.
- Removal of key values from persisted JSON after successful migration.
- Credential round-trip through a mocked OS vault.
- Fail-closed saves when the vault is unavailable.
- Preservation of the original legacy file when migration cannot complete.
