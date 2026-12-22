"""Tests for OS-backed API credential storage and legacy migration."""

import json

import pytest

from config import credential_store as store


class FakeKeyring:
    def __init__(self):
        self.values = {}

    def get_password(self, service, username):
        return self.values.get((service, username))

    def set_password(self, service, username, password):
        self.values[(service, username)] = password

    def delete_password(self, service, username):
        self.values.pop((service, username), None)


DEFAULTS = {
    "gemini_api_key": "",
    "openrouter_api_key": "",
    "providers": [],
    "models": [],
    "voice": {"enabled": True, "provider": "gemini", "model": "live-model", "voice": "Kore"},
}


def test_legacy_plaintext_keys_are_migrated_and_removed_from_json(tmp_path, monkeypatch):
    vault = FakeKeyring()
    monkeypatch.setattr(store, "_keyring", lambda: vault)
    path = tmp_path / "api_keys.json"
    legacy = {
        "gemini_api_key": "gemini-secret",
        "openrouter_api_key": "router-secret",
        "providers": [{"id": "openai", "name": "OpenAI", "api_key": "provider-secret"}],
        "models": [{"id": "gpt-test", "provider": "openai"}],
        "voice": {"enabled": False, "voice": "Aoede"},
    }
    path.write_text(json.dumps(legacy), encoding="utf-8")

    loaded = store.load_config(path, DEFAULTS)
    persisted = json.loads(path.read_text(encoding="utf-8"))

    assert loaded["gemini_api_key"] == "gemini-secret"
    assert loaded["openrouter_api_key"] == "router-secret"
    assert loaded["providers"][0]["api_key"] == "provider-secret"
    assert loaded["models"] == legacy["models"]
    assert loaded["voice"]["enabled"] is False
    assert "gemini_api_key" not in persisted
    assert "openrouter_api_key" not in persisted
    assert "api_key" not in persisted["providers"][0]


def test_save_keeps_secrets_out_of_json_and_round_trips(tmp_path, monkeypatch):
    vault = FakeKeyring()
    monkeypatch.setattr(store, "_keyring", lambda: vault)
    path = tmp_path / "api_keys.json"
    config = {
        **DEFAULTS,
        "gemini_api_key": "secret-value",
        "providers": [{"id": "deepseek", "name": "DeepSeek", "api_key": "provider-value"}],
        "models": [{"id": "model-a", "provider": "deepseek"}],
    }

    store.save_config(path, config)
    persisted = path.read_text(encoding="utf-8")
    loaded = store.load_config(path, DEFAULTS)

    assert "secret-value" not in persisted
    assert "provider-value" not in persisted
    assert loaded["gemini_api_key"] == "secret-value"
    assert loaded["providers"][0]["api_key"] == "provider-value"
    assert loaded["models"] == config["models"]


def test_save_fails_closed_when_os_vault_is_unavailable(tmp_path, monkeypatch):
    path = tmp_path / "api_keys.json"

    def unavailable():
        raise store.CredentialStoreError("vault unavailable")

    monkeypatch.setattr(store, "_keyring", unavailable)
    with pytest.raises(store.CredentialStoreError):
        store.save_config(path, {**DEFAULTS, "gemini_api_key": "must-not-leak"})

    assert not path.exists()


def test_non_secret_settings_can_be_saved_without_vault(tmp_path, monkeypatch):
    path = tmp_path / "api_keys.json"
    monkeypatch.setattr(
        store, "_keyring",
        lambda: (_ for _ in ()).throw(store.CredentialStoreError("vault unavailable")),
    )
    config = {**DEFAULTS, "models": [{"id": "local-model", "provider": "ollama"}]}

    store.save_config(path, config)
    assert json.loads(path.read_text(encoding="utf-8"))["models"] == config["models"]


def test_delete_credential_removes_vault_entry(monkeypatch):
    vault = FakeKeyring()
    vault.set_password(store.SERVICE_NAME, "provider:openai", "secret")
    monkeypatch.setattr(store, "_keyring", lambda: vault)

    store.delete_credential("provider:openai")

    assert vault.get_password(store.SERVICE_NAME, "provider:openai") is None


def test_failed_legacy_migration_preserves_original_file(tmp_path, monkeypatch):
    path = tmp_path / "api_keys.json"
    legacy = {**DEFAULTS, "gemini_api_key": "still-the-only-copy"}
    path.write_text(json.dumps(legacy), encoding="utf-8")

    def unavailable():
        raise store.CredentialStoreError("vault unavailable")

    monkeypatch.setattr(store, "_keyring", unavailable)
    loaded = store.load_config(path, DEFAULTS)

    assert loaded["gemini_api_key"] == "still-the-only-copy"
    assert json.loads(path.read_text(encoding="utf-8"))["gemini_api_key"] == "still-the-only-copy"
