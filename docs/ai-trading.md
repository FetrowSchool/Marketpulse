# Automatic AI-assisted simulated trading

## Policy and controls

The AI Trading Bot is independently enabled through an explicit button and defaults OFF.
GET `/api/ai-strategy/status` reports configuration, model, confirmed SMA signal, AI review,
combined decision, execution eligibility, latest action and account. POST
`/api/ai-strategy/config` accepts `enabled`, and optionally supported `symbol` and `interval`.
The frontend polls status every three seconds. Hiding the panel does not disable trading.
Replay disables these controls; an already enabled live bot can continue receiving real
provider arrivals independently of the browser's replay display.

BUY requires a confirmed SMA20-above-SMA50 crossover AND a validated AI BUY. SELL requires
a confirmed bearish crossover AND a validated AI SELL. HOLD, disagreement, invalid/missing
context, model failure or missing crossover cannot authorize an order. The model cannot
replace SMA confirmation. The original SMA-only strategy retains separate controls and
ownership; it is never a fallback for an unsuccessful AI request.

## Processing and timing

Committed provider observations and completed candle revisions enter the existing strategy
signal detector. `AIStrategy` reuses that detector and execution engine with a distinct
`sma20-50-ai-agreement-v1` scope. A background worker claims each pending crossover once,
then calls the decision service outside the database transaction and market ingestion path.
The request contains the existing actual saved market, completed-candle SMA, source/receipt
age and simulated-account context, plus both strategy configurations. See
[decision validation](ai-decisions.md). Network requests are timeout-bounded.

After validation, the exact confirming candle ID and direction must still match. Account
changes during inference reject approval. An approved agreement waits for a new persisted
quote whose ID is beyond the approval watermark and whose source AND receipt timestamps
are strictly later than approval. The feed must be fresh (`live` or
`real_time_unverified`); this does not assert exchange-certified real-time delivery.
Approval expires after the configured freshness threshold. Any account/ownership change,
revised/superseded signal or stale feed prevents execution. No quote means no fill.

BUY uses at most 20% of available cash, rounded down to whole shares. SELL closes only
shares owned by this AI strategy scope. Positions remain long-only, without leverage,
commissions or slippage. The existing paper account transaction validates, fills, updates
cash/basis and records ownership atomically. No brokerage is connected. Manual and SMA-only
ownership is protected; because strategies share cash, one strategy's activity can invalidate
another's pending AI approval. There is no duplicated accounting implementation.

## Persistence and recovery

Additive initialization creates `ai_strategy_config` and `ai_strategy_reviews` without
changing observations. Reviews join a unique persisted signal to a unique AI attempt and
retain approval/rejection reason, decision, account fingerprint, timestamps and quote
watermark. Final reviews cannot be updated or deleted. Existing strategy decision rows
retain status, order/fill IDs, actual execution observation ID and resulting account state.
The lineage is observation → candle → confirmed SMA signal → AI attempt/review → strategy
decision → paper order/fill → account snapshot.

Signal identity includes strategy, symbol, interval, confirming candle opening timestamp
and direction. Claim uniqueness, stable AI request identity and existing order/fill
constraints prevent repeat executions. Repeated delivery, revisions and reconnects cannot
rerun the same signal. Startup cancels pending/uncertain AI work and requires a new crossover;
it does not retry an uncertain request or resume an old approval. Enabled configuration is
persistent. Replay and backtests never invoke the live AI worker. Unexpected worker failures
suspend further work and appear in status; restart clears runtime suspension while canceling
old pending work.

## Verification — November 29, 2026

In disposable databases with deterministic mocked models, 16 new backend tests cover
BUY/BUY, SELL/SELL, HOLD/disagreement, invalid response, timeout/unavailability, stale feed,
insufficient cash/shares, disabled automation, incomplete candles, duplicate/revised events,
restart, account changes, expiration, ownership isolation and replay. Two new frontend
jsdom tests cover explicit enable, default OFF, replay-disabled controls and separated
recommendation/combined/action rendering.

The full application test drives provider-shaped synthetic messages through processing and
candle completion, waits for the background mocked model, and submits a later observation:
50 completed closes at $100 followed by a completed $120 candle establish the bullish
crossing (previous SMA20=SMA50=$100; current SMA20=$101, SMA50=$100.40). Only after that
confirmation and AI approval does the later $125 quote become eligible: floor($2,000/$125)
=16 shares, cost $2,000, cash $8,000. Repeated delivery and replay do not add fills.
A deterministic SELL path closes 16 shares at $90: proceeds $1,440, final cash $9,440,
realized loss $560, no remaining shares. Model fixtures are not real market observations.

Full results: **257 backend tests passed** (one dependency deprecation warning),
**63 frontend tests passed**, and **production build passed**. Logs are in
[evidence](evidence/2026-11-29-ai-trading/). Tests used the isolated source copy and locked
runtime described in the evidence log; source hashes verify equivalence.

## Limitations

This new bot was tested with mocked models, not enabled against the user's persistent
account or a real model. The prior real OpenRouter synthetic-context contract probe is
separate evidence, not proof of automatic live trading. The new bot panel has automated
jsdom coverage but no new browser pass in this stage. No profitability claim is made.
Strict snapshot validation may reject frequently changing market context during model
latency. Skipped decisions are terminal, not retried on the same crossover. A restart can
intentionally discard an unfilled opportunity. The worker processes requests serially;
shutdown waits for the configured request timeout. Shared account changes conservatively
invalidate pending approvals. Historical/backtest AI execution is not implemented.

## On-demand bot demo

The December 2 presentation feature is available through **Run bot demo** in the AI Trading
Bot panel. It runs a fixed AAPL / 1m scenario with synthetic prices and explicitly scripted
model replies. The demo has its own chart, account summary, decisions and fill history;
it does not change the selected market, live bot enablement or main simulated account.
Pause/resume, restart and close affect only the walkthrough. An independently enabled
live bot can continue watching real provider observations while the demo is displayed.

`POST /api/ai-strategy/demo` takes no input and builds the complete deterministic timeline
in a fresh temporary SQLite database. It reuses market normalization/candle construction,
completed-candle SMA/crossover rules, structured recommendation validation, the agreement
strategy and the existing paper ledger. Demo-only subclasses accept simulated provenance
and a demo feed/context; ordinary services retain their live-mode restrictions. These
internal policies cannot be selected by a client request or live configuration option.
The scripted provider does not access credentials or make network requests.

The scenario includes a BUY crossover rejected because the scripted response is HOLD,
an equal-SMA HOLD, a SELL crossover rejected because the response is BUY, and matching
BUY/SELL decisions followed by later executable fixture quotes. The successful BUY uses
floor(20% × $10,000 / $125) = 16 shares; cash becomes $8,000. Selling those 16 shares at
$90 gives $9,440 final cash/equity and a $560 realized loss. It intentionally demonstrates
accounting and decision rules without implying profitability.

All observations are stored as `simulated` with fixture metadata in that temporary database.
They are never inserted into the main market history, replay stream or account. The
temporary database is removed after generating the response; chart/timeline playback stays
in browser memory. The response includes DEMO/synthetic/scripted provenance. Repeating the
endpoint produces a new isolated run; restarting playback needs no additional executions.
No real AI inference, model availability, live trading success or predictive skill is
established by the demo. Ordinary request and live-bot paths remain available separately.
