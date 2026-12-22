import pytest

from memory import conversation_memory as conversations
from memory import data_controls


def test_retention_setting_validates_and_prunes_immediately(monkeypatch):
    old = {"id": "old", "date": "2020-01-01", "start_time": "10:00", "summary": "old"}
    recent = {"id": "recent", "date": "2099-01-01", "start_time": "10:00", "summary": "recent"}
    store = {"sessions": [old, recent], "current": None}
    monkeypatch.setattr(conversations, "load_conversations", lambda: store)
    saved = []
    monkeypatch.setattr(conversations, "_save", lambda value: saved.append(value.copy()))

    assert data_controls.set_conversation_retention(30) == 30
    assert conversations._retention_days() == 30
    assert len(saved) == 1
    assert [s["id"] for s in conversations._prune(store)["sessions"]] == ["recent"]

    with pytest.raises(ValueError):
        data_controls.set_conversation_retention(-1)
    with pytest.raises(ValueError):
        data_controls.set_conversation_retention(True)


def test_zero_retention_keeps_history(monkeypatch):
    monkeypatch.setenv("LESSAN_CONVERSATION_RETENTION_DAYS", "0")
    store = {"sessions": [
        {"id": "old", "date": "2000-01-01", "summary": "kept"}
    ], "current": None}
    assert conversations._prune(store)["sessions"][0]["id"] == "old"


def test_invalid_environment_retention_fails_closed(monkeypatch):
    monkeypatch.setenv("LESSAN_CONVERSATION_RETENTION_DAYS", "not-a-number")
    with pytest.raises(ValueError):
        conversations._retention_days()


def test_recover_interrupted_session_closes_without_discarding_turns():
    turns = [{"user": "hello", "lessan": "hi"}]
    current = {
        "id": "session-1", "date": "2020-01-01", "start_time": "10:00",
        "end_time": None, "turns_detail": turns,
    }
    store = {"sessions": [current], "current": current}

    assert conversations._recover_interrupted_session(store) is True
    assert store["current"] is None
    assert current["end_time"]
    assert current["recovered_after_crash"] is True
    assert current["turns_detail"] == turns


def test_recovery_is_noop_without_active_session():
    store = {"sessions": [], "current": None}
    assert conversations._recover_interrupted_session(store) is False


def test_clear_all_memory_clears_both_stores_without_deleting_key(monkeypatch):
    long_term = []
    history = []
    monkeypatch.setattr(
        "memory.memory_manager.save_memory",
        lambda value: long_term.append(value),
    )
    monkeypatch.setattr(
        conversations, "_save",
        lambda value: history.append(value),
    )

    data_controls.clear_all_memory()

    assert long_term == [conversations._empty_store() | {
        "identity": {}, "preferences": {}, "projects": {},
        "relationships": {}, "wishes": {}, "notes": {}
    }]
    assert history == [{"sessions": [], "current": None}]
