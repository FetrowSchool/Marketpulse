CREATE TABLE IF NOT EXISTS chat_conversations (
 id TEXT PRIMARY KEY,
 symbol TEXT NOT NULL,
 interval TEXT NOT NULL,
 mode TEXT NOT NULL CHECK(mode IN ('live','replay')),
 created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 conversation_id TEXT NOT NULL REFERENCES chat_conversations(id),
 request_id TEXT NOT NULL,
 request_fingerprint TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('user','assistant')),
 content TEXT NOT NULL,
 created_at TEXT NOT NULL,
 provider TEXT NOT NULL,
 model TEXT NOT NULL,
 context_json TEXT NOT NULL CHECK(json_valid(context_json)),
 status TEXT NOT NULL CHECK(status IN ('pending','complete','failed')),
 error TEXT,
 UNIQUE(request_id,role)
);
CREATE INDEX IF NOT EXISTS idx_chat_conversation ON chat_messages(conversation_id,id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_chat_one_pending ON chat_messages(conversation_id)
 WHERE role='assistant' AND status='pending';
CREATE TRIGGER IF NOT EXISTS chat_messages_terminal BEFORE UPDATE ON chat_messages
WHEN OLD.status!='pending'
BEGIN SELECT RAISE(ABORT,'Chat messages are immutable'); END;
CREATE TRIGGER IF NOT EXISTS chat_messages_no_delete BEFORE DELETE ON chat_messages
BEGIN SELECT RAISE(ABORT,'Chat messages are retained'); END;
