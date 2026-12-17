CREATE TABLE IF NOT EXISTS chat_incoming_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_name TEXT NOT NULL,
    chat_key_hmac TEXT NOT NULL,
    alternate_chat_key_hmac TEXT,
    message_key_hmac TEXT NOT NULL,
    message_timestamp INTEGER NOT NULL,
    is_unread INTEGER NOT NULL DEFAULT 1 CHECK (is_unread IN (0, 1)),
    UNIQUE (session_name, message_key_hmac)
);

CREATE INDEX IF NOT EXISTS idx_chat_incoming_latest
    ON chat_incoming_messages (session_name, chat_key_hmac, message_timestamp DESC, id DESC);

CREATE INDEX IF NOT EXISTS idx_chat_incoming_unread
    ON chat_incoming_messages (session_name, chat_key_hmac, id)
    WHERE is_unread = 1;

CREATE INDEX IF NOT EXISTS idx_chat_incoming_alternate
    ON chat_incoming_messages (session_name, alternate_chat_key_hmac, message_timestamp DESC, id DESC)
    WHERE alternate_chat_key_hmac IS NOT NULL;

CREATE TABLE IF NOT EXISTS chat_incoming_sync (
    session_name TEXT PRIMARY KEY,
    synced_through INTEGER NOT NULL
);
