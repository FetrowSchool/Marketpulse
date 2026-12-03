CREATE TABLE IF NOT EXISTS ai_strategy_config (
 id INTEGER PRIMARY KEY CHECK(id=1),
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
 symbol TEXT NOT NULL CHECK(symbol IN ('AAPL','MSFT','NVDA','SPY')),
 interval TEXT NOT NULL CHECK(interval IN ('1m','5m','15m')),
 updated_timestamp TEXT NOT NULL
);
INSERT OR IGNORE INTO ai_strategy_config VALUES(1,0,'AAPL','1m','1970-01-01T00:00:00.000000Z');
CREATE TABLE IF NOT EXISTS ai_strategy_reviews (
 signal_id TEXT PRIMARY KEY REFERENCES strategy_signals(signal_id),
 ai_decision_id INTEGER UNIQUE REFERENCES ai_decisions(id),
 status TEXT NOT NULL CHECK(status IN ('requesting','approved','rejected','canceled')),
 combined_decision TEXT NOT NULL CHECK(combined_decision IN ('BUY','SELL','HOLD')),
 reason TEXT NOT NULL,
 created_at TEXT NOT NULL,
 resolved_at TEXT,
 eligible_after_id INTEGER,
 account_fingerprint TEXT
);
CREATE TRIGGER IF NOT EXISTS ai_strategy_reviews_no_delete BEFORE DELETE ON ai_strategy_reviews
BEGIN SELECT RAISE(ABORT,'AI strategy reviews are retained'); END;
CREATE TRIGGER IF NOT EXISTS ai_strategy_reviews_terminal_immutable BEFORE UPDATE ON ai_strategy_reviews
WHEN OLD.status != 'requesting'
BEGIN SELECT RAISE(ABORT,'Final AI agreement reviews are immutable'); END;
