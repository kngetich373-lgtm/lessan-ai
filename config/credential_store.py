"""OS-backed credential storage and safe migration for Lessan AI.

API keys are stored in the operating system credential vault via Python
Keyring (Windows Credential Manager, macOS Keychain, or a Linux Secret
Service backend). Non-secret provider/model/voice settings remain JSON.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

SERVICE_NAME = "LessanAI"
TOP_LEVEL_SECRETS = ("gemini_api_key", "openrouter_api_key")


class CredentialStoreError(RuntimeError):
    """Raised when credentials cannot be safely persisted in the OS vault."""


def _keyring():
    try:
        import keyring
        backend = keyring.get_keyring()
        if getattr(backend, "priority", 0) <= 0:
            raise RuntimeError("No usable operating-system credential vault is available.")
        return keyring
    except Exception as exc:
        raise CredentialStoreError(
            "Secure credential storage is unavailable. Install/configure an OS "
            "credential vault (Windows Credential Manager, macOS Keychain, or "
            "Linux Secret Service) before saving API keys."
        ) from exc


def _secret_entries(config: dict[str, Any]) -> dict[str, str]:
    entries = {}
    for name in TOP_LEVEL_SECRETS:
        value = config.get(name)
        if value:
            entries[name] = str(value)
    for provider in config.get("providers", []) or []:
        if not isinstance(provider, dict):
            continue
        provider_id = str(provider.get("id") or "").strip()
        value = provider.get("api_key")
        if provider_id and value:
            entries[f"provider:{provider_id}"] = str(value)
    return entries


def _without_secrets(config: dict[str, Any]) -> dict[str, Any]:
    safe = dict(config)
    for name in TOP_LEVEL_SECRETS:
        safe.pop(name, None)
    providers = []
    for provider in config.get("providers", []) or []:
        if isinstance(provider, dict):
            clean = dict(provider)
            clean.pop("api_key", None)
            providers.append(clean)
        else:
            providers.append(provider)
    if "providers" in safe:
        safe["providers"] = providers
    return safe


def _atomic_json_write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.chmod(temp_name, 0o600)
        except OSError:
            pass
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def load_config(path: str | Path, defaults: dict[str, Any]) -> dict[str, Any]:
    """Load settings and migrate legacy plaintext API keys into the OS vault."""
    target = Path(path)
    data = json.loads(json.dumps(defaults))
    if target.exists():
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data.update(raw)
                data["voice"] = {**defaults.get("voice", {}), **(raw.get("voice") or {})}
        except (OSError, ValueError, TypeError):
            pass

    legacy_secrets = _secret_entries(data)
    if legacy_secrets:
        try:
            vault = _keyring()
            for name, value in legacy_secrets.items():
                vault.set_password(SERVICE_NAME, name, value)
            _atomic_json_write(target, _without_secrets(data))
        except Exception:
            # Do not destroy the only copy of a user's legacy credentials.
            # Saving new credentials remains fail-closed in save_config().
            return data

    try:
        vault = _keyring()
        for name in TOP_LEVEL_SECRETS:
            value = vault.get_password(SERVICE_NAME, name)
            if value is not None:
                data[name] = value
        for provider in data.get("providers", []) or []:
            if isinstance(provider, dict):
                provider_id = str(provider.get("id") or "").strip()
                if provider_id:
                    value = vault.get_password(SERVICE_NAME, f"provider:{provider_id}")
                    if value is not None:
                        provider["api_key"] = value
    except CredentialStoreError:
        # Reading non-secret settings must still work on systems where a
        # credential backend has not been configured yet.
        pass
    return data


def delete_credential(name: str) -> None:
    """Delete one managed credential from the operating-system vault."""
    try:
        vault = _keyring()
        try:
            vault.delete_password(SERVICE_NAME, name)
        except Exception:
            # Deleting a missing credential is an idempotent operation.
            pass
    except CredentialStoreError:
        raise


def save_config(path: str | Path, config: dict[str, Any]) -> None:
    """Persist secrets to the OS vault and atomically write non-secret JSON."""
    target = Path(path)
    secrets = _secret_entries(config)
    vault = _keyring() if secrets else None
    if vault is not None:
        for name, value in secrets.items():
            try:
                vault.set_password(SERVICE_NAME, name, value)
            except Exception as exc:
                raise CredentialStoreError(
                    f"Could not save credential '{name}' to the operating-system vault."
                ) from exc
    _atomic_json_write(target, _without_secrets(config))
