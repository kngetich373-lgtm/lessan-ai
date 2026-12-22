"""User-facing privacy and retention controls for Lessan AI memory.

The encryption key is intentionally retained when data is cleared so the
application can continue using encrypted storage without key rotation hazards.
"""
from __future__ import annotations

import os


def set_conversation_retention(days: int) -> int:
    """Set retention in days (0 disables age-based deletion) and prune now."""
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError("Retention days must be a non-negative integer.")
    os.environ["LESSAN_CONVERSATION_RETENTION_DAYS"] = str(days)
    from memory import conversation_memory

    store = conversation_memory.load_conversations()
    conversation_memory._save(store)
    return days


def get_conversation_retention() -> int:
    """Return the active process retention setting; zero means unlimited."""
    raw = os.environ.get("LESSAN_CONVERSATION_RETENTION_DAYS", "0").strip()
    try:
        days = int(raw)
    except ValueError as exc:
        raise ValueError("Conversation retention setting is invalid.") from exc
    if days < 0:
        raise ValueError("Conversation retention setting cannot be negative.")
    return days


def clear_long_term_memory() -> None:
    """Remove all long-term facts while retaining encrypted-store usability."""
    from memory import memory_manager

    memory_manager.save_memory(memory_manager._empty_memory())


def clear_conversation_history() -> None:
    """Remove all conversation history, including any active session."""
    from memory import conversation_memory

    conversation_memory._save(conversation_memory._empty_store())


def clear_all_memory() -> None:
    """Clear both memory stores. The OS-vault encryption key is preserved."""
    clear_long_term_memory()
    clear_conversation_history()
