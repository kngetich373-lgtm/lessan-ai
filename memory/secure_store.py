"""Authenticated encryption for local memory files using an OS-vault key.

Legacy plaintext JSON is read and migrated on the next successful save. If the
OS credential vault is unavailable, writes fail closed and source files remain
untouched. This module deliberately does not generate a sidecar key file.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

SERVICE = "LessanAI.Memory"
KEY_NAME = "memory-encryption-key"
MAGIC = "LESSAN-AI-ENC1:"


class MemoryStorageError(RuntimeError):
    pass


def _fernet():
    try:
        import keyring
        from cryptography.fernet import Fernet
        backend = keyring.get_keyring()
        if getattr(backend, "priority", 0) <= 0:
            raise RuntimeError("No OS credential vault backend")
        key = keyring.get_password(SERVICE, KEY_NAME)
        if not key:
            key = Fernet.generate_key().decode("ascii")
            keyring.set_password(SERVICE, KEY_NAME, key)
        return Fernet(key.encode("ascii"))
    except Exception as exc:
        raise MemoryStorageError(
            "Memory encryption requires an available OS credential vault. "
            "Unlock/configure Windows Credential Manager, macOS Keychain, or "
            "Linux Secret Service, then retry."
        ) from exc


def read_json(path: str | Path, default: Any):
    target = Path(path)
    if not target.exists():
        return default
    raw = target.read_bytes()
    if raw.startswith(MAGIC.encode("ascii")):
        try:
            payload = _fernet().decrypt(raw[len(MAGIC):])
            return json.loads(payload.decode("utf-8"))
        except MemoryStorageError:
            raise
        except Exception as exc:
            raise MemoryStorageError(
                f"Cannot decrypt memory file '{target.name}'. Data was not modified."
            ) from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise MemoryStorageError(
            f"Cannot read legacy memory file '{target.name}'. Data was not modified."
        ) from exc


def write_json(path: str | Path, data: Any) -> None:
    target = Path(path)
    try:
        encrypted = _fernet().encrypt(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        )
        payload = MAGIC.encode("ascii") + encrypted
    except MemoryStorageError:
        raise
    except Exception as exc:
        raise MemoryStorageError("Memory encryption failed; no file was changed.") from exc

    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.chmod(temp_name, 0o600)
        except OSError:
            pass
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def delete_file(path: str | Path) -> bool:
    target = Path(path)
    if not target.exists():
        return False
    target.unlink()
    return True
