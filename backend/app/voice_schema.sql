CREATE TABLE IF NOT EXISTS voice_sessions (
 id TEXT PRIMARY KEY,
 request_id TEXT NOT NULL UNIQUE,
 fingerprint TEXT NOT NULL,
 symbol TEXT NOT NULL,
 interval TEXT NOT NULL,
 mode TEXT NOT NULL,
 call_id TEXT,
 state TEXT NOT NULL CHECK(state IN ('creating','active','cleanup_pending','ended','failed')),
 created_at TEXT NOT NULL,
 expires_at TEXT NOT NULL,
 last_seen TEXT NOT NULL,
 reason TEXT,
 context_reads INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_voice_active ON voice_sessions(state,expires_at);
