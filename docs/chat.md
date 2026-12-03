# Grounded workstation chat

## API and interface

`POST /api/ai/chat` accepts `message` (1–4,000 characters), optional `conversation_id`,
optional `request_id`, `symbol` (default AAPL), `interval` (default1m), and `mode`
(live/replay). The dashboard always supplies the current selection and a stable request ID.
The result includes conversation/message IDs, answer content, complete/failed/pending status,
provider/model, UTC timestamp, error code and the retrieved context. Unsupported inputs get
422, identity/selection conflicts get409, unknown conversations404, storage failures503.
Provider failures are saved failed messages with no fabricated answer.

`GET /api/ai/chat/{conversation_id}` restores the latest100saved messages in chronological
order. The panel remembers only the conversation ID in localStorage, separately for each
symbol/interval/mode. It displays history, input, loading/errors and an expandable context
snapshot next to each assistant response. New conversation resets the selection's local
pointer, not the saved database records. Collapsing the panel leaves the dashboard accessible.
Only twelve prior completed messages are supplied to the model; old answers are explicitly
not an authority for current values. Retry reuses the original request identity. An interrupted
pending request is retained and never silently reissued; a new conversation may be required
following a server crash. One pending request per conversation prevents interleaved answers.

## Retrieved information and boundaries

One SQLite read snapshot supplies selected-symbol quote/source/receipt timestamps, feed
state, source/receipt age, recent completed candles, SMA20/SMA50 and confirmed crossovers.
Additional retrieved sections include:

- Last10raw observations for the selected symbol, without arbitrary provider payloads.
- Current simulated account cash, equity, realized/unrealized P/L, positions and mark provenance.
- Last20orders and20fills across the whole account, with order/observation links and timestamps.
- Last10selected-symbol/interval strategy decisions, AI attempts and agreement reviews,
  including status, explanation, skip reason and order/fill references.
- Latest saved backtest across the workstation, with its actual symbol/configuration, result
  summary, assumptions, quality and input identity. Large candle/equity/trade arrays are omitted.

The context display includes source, timestamps, record IDs/summaries, retrieval limits and
missing sections. Empty records and insufficient SMA windows are identified rather than filled
with invented values. Account/trades/latest backtest are explicitly workstation-wide, while
market/strategy data are scoped to the selected symbol/interval. Another conversation's
messages are never included. This is a local single-user app; conversation IDs are not an
authentication mechanism and the service should not be exposed publicly without access control.

The chatbot can explain stale records without requiring fresh data. A freshness flag checks
both quote timestamps against configured thresholds; the source feed state remains separate.
In replay view, chat reads the saved database and current simulated account, **not the replay
cursor's historical account state**. Both prompt and UI state that limitation. Each answer is
a snapshot, not a continuously updating price or valuation.

## Model behavior and security

Chat reuses the existing OpenRouter HTTP adapter, model/key/timeout configuration, bounded
response size and sanitized failure handling. Its output budget is 6,000 tokens; structured
decision requests retain their separate 1,500-token budget. The system prompt limits workstation facts to
the attached snapshot, labels simulated/historical data, identifies missing/stale information,
and rejects conversational trade execution. General SMA/accounting concepts may be explained.
The model must return JSON containing `answer` and `references` to supplied context sections.
Malformed responses, blank answers and nonexistent references are rejected. References prove
which sections were named, not that every natural-language claim is factually correct; users
can inspect the actual records. No profitability or future-return guarantee is made.

No tools or function calls are offered to the model. Chat can write only its conversations and
messages, never account/strategy/order/fill state. Provider credentials stay in ignored backend
configuration and are not included in prompts or responses. Known key/Bearer strings and the
configured key are redacted from saved text; users should not type secrets. User messages and
bounded market/account context are transmitted to the configured provider upon Send. Reset
retains saved history, so it is not a deletion/privacy-erasure action.

## Verification — November29,2026

Seventeen new deterministic backend tests cover market, indicators, account, trade history,
backtests, missing/stale records, timeout/unavailability, invalid responses/references,
conversation persistence, idempotency, symbol/interval/mode isolation, API validation,
secret redaction and absence of trading side effects. Three frontend tests cover sending,
context display, reset, safe retry identity, selection changes and restored history.

Full regression: **274backend tests passed**, one Starlette/httpx deprecation warning;
**66frontend tests passed**; production build passed. Tests used the isolated dependency
copy `/private/tmp/marketpulse-ai-20261129`, with source hashes and installed locked package
versions checked against the workspace. [Raw evidence](evidence/2026-11-29-chat/).
No browser verification is claimed for this new panel; frontend tests use jsdom.

A real OpenRouter request to `nvidia/nemotron-3-ultra-550b-a55b:free` completed and passed
chat JSON/reference validation using a **disposable new simulated account with no market
observations**. It correctly reported $10,000 simulated cash and unavailable current AAPL
price/disconnected feed. No user's account or Yahoo data was used and no trade was placed.
The first sandboxed attempt returned provider_unavailable; the network-enabled retry succeeded.
[Sanitized live-provider result](evidence/2026-11-29-chat/live-provider.json).
This verifies that one provider response works, not universal grounding accuracy or live
market analysis. Model availability/latency and answer quality can vary. No vision/audio was
added during that chat implementation stage.

## Integrated verification — November 30, 2026

The complete dashboard now has actual browser verification. A real OpenRouter response
from `nvidia/nemotron-3-ultra-550b-a55b:free` correctly reported the retrieved synthetic
MSFT SMA values (98.5/99.4), unavailable feed, last simulated SELL of 4 shares at $110,
$9,440 cash and $9,440 ending equity in the latest fixture backtest. Conversation history
restored after switching symbols. These facts were checked against saved disposable records,
not treated as live market data or proof that all future answers are accurate.

A broad request failed with `provider_incomplete_response` at the shared 1,500-token
budget. A dedicated ChatProvider now permits 6,000 output tokens without changing the
decision transport. The next broad request timed out; later concise requests succeeded.
Audit requests allowed 60 seconds; the normal configured timeout is unchanged. Failures
remain persisted and visible. A regression test verifies the independent output budgets.

Full current checks: 309 backend tests, 87 frontend tests and production build passed.
[Integrated review](part-4.3-review.md), [actual answers/context](evidence/2026-11-30-final/chat-results.json),
[browser screenshot](evidence/2026-11-30-final/browser-chat.jpg).
