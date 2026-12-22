"""Tests for encrypted local memory storage and safe migration."""

import json

import pytest
from cryptography.fernet import Fernet

from memory import secure_store


class FakeFernet:
    def __init__(self):
        self.fernet = Fernet(Fernet.generate_key())

    def encrypt(self, value):
        return self.fernet.encrypt(value)

    def decrypt(self, value):
        return self.fernet.decrypt(value)


def test_legacy_json_is_read_and_next_write_migrates_to_ciphertext(tmp_path, monkeypatch):
    path = tmp_path / "long_term.json"
    legacy = {"identity": {"name": {"value": "Ada"}}, "notes": {}}
    path.write_text(json.dumps(legacy), encoding="utf-8")
    fake = FakeFernet()
    monkeypatch.setattr(secure_store, "_fernet", lambda: fake)

    loaded = secure_store.read_json(path, {})

    assert loaded == legacy
    secure_store.write_json(path, loaded)
    raw = path.read_bytes()

    assert raw.startswith(secure_store.MAGIC.encode("ascii"))
    assert b"Ada" not in raw
    assert secure_store.read_json(path, {}) == legacy


def test_vault_unavailable_does_not_overwrite_existing_plaintext(tmp_path, monkeypatch):
    path = tmp_path / "conversation_memory.json"
    original = json.dumps({"sessions": [], "current": None}).encode()
    path.write_bytes(original)

    def unavailable():
        raise secure_store.MemoryStorageError("vault unavailable")

    monkeypatch.setattr(secure_store, "_fernet", unavailable)

    with pytest.raises(secure_store.MemoryStorageError):
        secure_store.write_json(path, {"sessions": ["new"], "current": None})

    assert path.read_bytes() == original


def test_corrupt_ciphertext_is_rejected_without_replacement(tmp_path, monkeypatch):
    path = tmp_path / "long_term.json"
    original = secure_store.MAGIC.encode("ascii") + b"not-valid-ciphertext"
    path.write_bytes(original)
    monkeypatch.setattr(secure_store, "_fernet", lambda: FakeFernet())

    with pytest.raises(secure_store.MemoryStorageError):
        secure_store.read_json(path, {})

    assert path.read_bytes() == original


def test_atomic_encrypted_write_round_trip_nested_conversation(tmp_path, monkeypatch):
    path = tmp_path / "conversation_memory.json"
    fake = FakeFernet()
    monkeypatch.setattr(secure_store, "_fernet", lambda: fake)
    value = {
        "sessions": [{
            "id": "session-1",
            "turns_detail": [{"user": "private message", "lessan": "private reply"}],
        }],
        "current": None,
    }

    secure_store.write_json(path, value)

    assert b"private message" not in path.read_bytes()
    assert secure_store.read_json(path, {}) == value
