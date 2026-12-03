CREATE TABLE IF NOT EXISTS ai_decisions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 request_key TEXT NOT NULL UNIQUE,
 request_fingerprint TEXT NOT NULL,
 symbol TEXT NOT NULL,
 provider TEXT NOT NULL,
 model TEXT NOT NULL,
 requested_at TEXT NOT NULL,
 context_identity TEXT NOT NULL,
 context_json TEXT NOT NULL CHECK(json_valid(context_json)),
 status TEXT NOT NULL CHECK(status IN ('pending','accepted','rejected')),
 raw_response TEXT,
 result_json TEXT CHECK(result_json IS NULL OR json_valid(result_json))
);
CREATE INDEX IF NOT EXISTS idx_ai_decisions_symbol ON ai_decisions(symbol,id);
CREATE TRIGGER IF NOT EXISTS ai_decisions_no_delete
BEFORE DELETE ON ai_decisions BEGIN SELECT RAISE(ABORT,'AI attempts are retained'); END;
CREATE TRIGGER IF NOT EXISTS ai_decisions_terminal_immutable
BEFORE UPDATE ON ai_decisions WHEN OLD.status != 'pending'
BEGIN SELECT RAISE(ABORT,'Final AI decisions are immutable'); END;
