# Memory privacy, deletion, and retention controls

Lessan AI exposes programmatic controls through `memory.data_controls`:

- `clear_long_term_memory()` clears distilled facts and preferences.
- `clear_conversation_history()` clears all saved sessions, including the active session.
- `clear_all_memory()` clears both stores.
- `set_conversation_retention(days)` configures age-based conversation pruning and applies it immediately.
- `get_conversation_retention()` reads the active process setting.

## Retention behavior

The default is `0` (unlimited age retention), while the existing hard cap of
60 sessions and bounded turn/summary sizes remain in force. A positive value
removes finalized sessions older than that many calendar days during the next
save. A live session is never removed by age-based pruning.

The desktop Settings > Memory panel saves the selected retention period in the
application configuration and applies it immediately. The environment variable
`LESSAN_CONVERSATION_RETENTION_DAYS` is the runtime override used by the
memory layer. Invalid and negative values are rejected rather than interpreted
as unlimited retention.

## Deletion and encryption keys

Memory deletion writes an encrypted empty store. It does not delete the
OS-vault encryption key. This is intentional: deleting the key while other
encrypted memory files or backups exist would make those files unrecoverable.
Key rotation and secure backup deletion require a separate explicit workflow.

## Crash recovery

On startup, if the persisted conversation store contains an unfinished current
session, Lessan AI marks it as recovered after an unclean exit, closes its
session interval, and preserves buffered turns. The next session is then
started normally. Recovery does not call an AI provider and does not discard
the prior transcript.

Deletion and retention controls are available in the desktop Settings >
Memory panel and through the Python API. UI interaction tests and full
cross-platform manual verification remain release gates.
