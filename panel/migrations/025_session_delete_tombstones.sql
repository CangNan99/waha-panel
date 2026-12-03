-- Keep a local record while WAHA finishes deleting a session.
CREATE TABLE IF NOT EXISTS session_delete_tombstones (
    session_name TEXT PRIMARY KEY,
    deleted_at INTEGER NOT NULL
);
