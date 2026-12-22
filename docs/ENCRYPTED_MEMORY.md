# Encrypted local memory

Lessan AI long-term facts and conversation history are encrypted at rest using
Fernet authenticated encryption. The encryption key is stored in the operating
system credential vault through Python Keyring; no adjacent plaintext key file
is created.

## Platform requirements

- Windows: Windows Credential Manager.
- macOS: macOS Keychain.
- Linux/Kali: Secret Service backend (GNOME Keyring/KWallet), with a working
  user D-Bus session and unlocked vault.

The key is stored under service `LessanAI.Memory` and account
`memory-encryption-key`. Back up the OS credential vault using the platform's
supported backup/recovery method. Losing the key means encrypted memory cannot
be recovered.

## Existing memory files

Existing plaintext `memory/long_term.json` and
`memory/conversation_memory.json` files are read for migration. Their next
successful save atomically replaces the plaintext file with authenticated
ciphertext. The application does not delete or replace a legacy file when the
OS vault is unavailable. Configure/unlock the vault and retry.

Encrypted files begin with a format marker and contain no readable transcript
or memory values. Corrupt or undecryptable encrypted files are rejected rather
than silently replaced with empty memory.

## Privacy and retention

Conversation history is bounded by the existing session, turn, and summary
limits in `memory/conversation_memory.py`. Long-term memory remains bounded by
the existing memory character limit. Deleting memory files does not by itself
delete the encryption key from the OS vault; key deletion should only be done
when all encrypted memory files using that key have been intentionally removed
or securely backed up.
