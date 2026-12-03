# MarketPulse integrated review — November 30, 2026

This audit covers Parts 4.1–4.3 on `codex/experimental`. Functionality is implemented,
but full live-market AI-assisted execution is **not demonstrated**. No report edits,
new commits, pushes or submission video were made. Current Git HEAD is the previously
submitted Part 4.2 commit; it does not contain the local Part 4.3 implementation.

## Verification matrix

| Requirement | Evidence and status |
| --- | --- |
| Yahoo streaming, normalization, UTC source/receipt times | **Verified:** current real probe received 35 AAPL observations through pinned yfinance 1.8.0; no historical polling fallback. Real-time entitlement remains unverified. |
| Chart, volume, source age and feed status | **Verified:** integrated browser shows candles/SMA/markers, unavailable feed and retained prices. Actual Yahoo volume stays unavailable; visible volume bars were explicitly synthetic reliable fixtures. |
| WebSockets, subscriptions, disconnection/reconnection | **Verified:** current browser connected through FastAPI; backend restart preserved values and automatically reconnected. Offline tests cover multiple clients, symbol isolation, bounded queues and commit-before-publish. |
| SQLite identity, revisions, duplicates, late events | **Verified:** constraints/triggers and deterministic tests pass; 35 captured observations reinserted without duplicates. Source and receipt metadata preserved.22tables survive two initializations in a SQLite-aware backup. |
| Replay and unavailable-feed behavior | **Verified:** browser loaded, played, paused, resumed, completed 16/16 events, restarted/stopped and returned to Live with feed disabled. Read-only replay twice preserves identical recorded order/hash. |
| SMA20/50, BUY/SELL, completion/provisional rules | **Verified:** batch/incremental compared with Fraction and pandas; 360 points, max error 2.3283064365386963e-10 USD, tolerance 1e-9 absolute/0 relative. Browser shows both lines and crossover details. Incomplete candles never confirm execution. |
| Simulated account, orders/fills, cash/positions/P&L | **Verified:** integer micro-USD ledger tests and browser partial-sale example below. No brokerage or real trades. Missing saved marks correctly make valuation unavailable. |
| SMA automation | **Verified with deterministic fixtures:** future completed signals, later executable quote, 20% whole-share sizing, ownership, restart/idempotency and replay isolation. Browser strategy panel/status displayed; earlier dated browser auto-fill evidence remains separate. |
| Backtesting, equity curve, trade history, no look-ahead | **Verified:** shared SMA rule, availability-aware next-open events, first completed revisions, isolated accounts. Current browser and deterministic repeated results below. |
| AI decision endpoint and structured validation | **Verified with mocks:** BUY/SELL/HOLD, invalid JSON/actions/fields, wrong symbol/timestamp/indicators, stale context, timeout/unavailable and duplicates. Real structured HOLD verification on synthetic context is retained from November 29. Current recorded input was safely rejected before model invocation. |
| AI agreement automation and audit trail | **Verified with mocks:** actual processing/ledger code, persisted crossover→AI attempt→review→decision→order/fill links, agreement, fresh later quote, default OFF, no fallback. Current browser enable/disable worked. **No complete real-market + real-model automatic fill demonstrated.** |
| Grounded chat and conversation persistence | **Verified:** current real-provider six-fact answer matches saved fixture records; failed attempts persisted; switching symbols/restoring history works. Mocked tests cover all requested question categories, missing/stale records and isolation. |
| Actual image capture and vision | **Verified:** browser capture submitted an actual PNG to image-capable OpenRouter model; image hash/metadata/answer retained. Corrected output identifies simulated chart. Invalid/oversize images and provider failures tested with mocks. Visual descriptions are not mathematically verified. |
| Two-way voice and lifecycle | **Partially independently verified:** November 29 actual OpenAI audio SDP and hangup succeeded; user reported microphone prompt and “Connected and heard a reply” after a spoken-question instruction. Current integrated panel/config displayed; all lifecycle/permission/cleanup tests pass. No new microphone session or packet/content measurement in this audit. |
| GitHub Actions | **Configured and previously run:** hosted push run for committed Part 4.2 HEAD succeeded. Current Part 4.3 changes have no hosted run because they remain uncommitted/unpushed. |
| Browser/responsive and clean setup | **Verified with stated scope:** current complete app in isolated browser; 390 px layout has no document overflow. Fresh current-source dependencies/tests/build/startup pass. A clean local shared-object checkout of committed Part 4.2 starts; no Part 4.3 commit exists to check out. |

## Actual test results and environment

Fresh source snapshot `/private/tmp/marketpulse-final-20261130`, fresh `.venv` and
`node_modules`, no copied secrets or user database. Python 3.13.15, Node 24.20.0,
npm 11.19.0. Exact dependency locks were installed; final hashes compare the tested runtime
source/tests/configuration to the workspace. No dependency lock changes were made.
All 122 compared files matched. `git diff --check` also completed without errors.

Files changed during this audit (separate from the pre-existing Part 4.3 working tree):

- `backend/app/services/chat.py`, `backend/tests/test_chat.py`, `backend/.env.example`.
- `frontend/src/App.vue`, `frontend/src/components/MarketChart.vue`,
  `frontend/src/components/BacktestPanel.vue`, and their two component test files.
- `README.md`, `AGENTS.md`, `design.md`, `AI-USE.md`, `docs/architecture.md`,
  `docs/database.md`, `docs/chat.md`, `docs/vision.md`, `docs/evidence-log.md`.
- This review and `docs/evidence/2026-11-30-final/` logs, screenshots, traces and audit scripts.

| Command | Result |
| --- | --- |
| `python3.13 -m venv .venv`; `.venv/bin/python -m pip install -r backend/requirements-lock.txt` | Passed |
| `cd frontend && npm ci` | Passed; four moderate transitive development advisories |
| `cd backend && MARKETPULSE_FEED_ENABLED=false ../.venv/bin/python -m pytest` | **309 passed**,0 failed,1 Starlette/httpx deprecation warning; 23.41 s |
| `cd frontend && npm test` | **87 passed**,20 files,0 failed; 1.38 s |
| `cd frontend && npm run build` | **Passed**,42 modules; 555 ms |
| `cd backend && ../.venv/bin/python scripts/verify_references.py` | Passed; 360 synthetic points against Fraction/pandas |
| `.venv/bin/python -m pip check` | No broken requirements |

[Backend output](evidence/2026-11-30-final/backend-tests.txt),
[JUnit cases](evidence/2026-11-30-final/backend-junit.xml),
[frontend output](evidence/2026-11-30-final/frontend-tests.txt),
[build output](evidence/2026-11-30-final/frontend-build.txt),
[reference values](evidence/2026-11-30-final/sma-reference.json),
[tested-source hashes](evidence/2026-11-30-final/source-hashes.json).

SMA examples: closes 1…50 yield SMA20=40.5/SMA50=25.5. Fifty 100 closes then 120
yield 101/100.4 and BUY; then 80 yields 100/100 and HOLD; another 80 yields 99/99.6 and SELL.
Equality uses exact Decimal comparisons; the reference tolerance does not change crossings
or ledger arithmetic. Revisions replace derived display slots, not stored observations or fills.

## Decision/accounting traces and data honesty

**Actual provider / then recorded:** the 35 AAPL messages in the current capture retain
their original decoded fields, identities and source/receipt timestamps. Reprocessing
produces two completed 1m candles. There is insufficient SMA20/50 history, and at audit
request time the saved quote was stale. The decision endpoint persisted
`stale_or_delayed_market_data`, NO_ACTION, no model invocation, no orders and unchanged
$10,000 cash. There is no invented crossover or simulated real-provider success.
[Live capture](evidence/2026-11-30-final/yahoo-provider.json),
[recorded trace](evidence/2026-11-30-final/recorded-pipeline.json).

**Separate synthetic/mocked full execution trace:** 50 completed 100 closes, then a completed
120 candle confirm BUY at 101/100.4. A mocked matching validated BUY creates an approval;
no fill occurs yet. A subsequent observed fixture 125 quote supplies the actual recorded
execution ID: floor(20%×10000/125)=16 shares, cash 8000. Equality at the next 80 close is HOLD;
another 80 close confirms SELL, a matching mocked response approves it, and a later 90 quote
closes 16 shares. Cash/equity 9440, realized −560, no remaining position. Tests exercise the
real normalization/commit callback through the application factory separately from this
exported engine trace. Neither synthetic prices nor mocked recommendations are live evidence.
[Signals/reviews/decisions/orders/fills/account](evidence/2026-11-30-final/mocked-agreement-trace.json).

**Browser manual accounting:** BUY 10 MSFT @ $100 gives cash 9000/basis 1000. SELL 4 @ $110 gives
cash 9440, remaining 6 shares/basis 600, average 100 and realized 40. With a clearly synthetic
saved 90 mark, market value 540, unrealized −60 and equity 9980=9440+540. Before the mark existed,
the UI honestly showed valuation unavailable. Zero fees/slippage. Replay/backtests/AI chat
did not add fills or modify this account. [Ledger evidence](evidence/2026-11-30-final/browser-account.json).

**Browser backtest:** 54 synthetic MSFT candles, same 50×100/120/80/80/90 close sequence,
next-bar opens 125 and 90: 16 shares bought/sold, one completed round trip/two fills,
ending 9440, return −5.6%, realized −560, unrealized 0. Equity minimum 9280 and peak 10000
give 7.2% maximum drawdown. Repeated runs at the same snapshot match exactly. An initial
comparison differed only because the separately inserted valuation quote advanced the
snapshot ID 61→62; input candle hash and performance were unchanged. Rerunning at 62
confirmed exact result equality. SPY's empty history reported “need at least 51, found 0.”
[Repeat results](evidence/2026-11-30-final/browser-backtest-repeat.json).

## Browser and real-model observations

The actual complete Vue app ran at localhost 5177 with backend 8004, a disposable account,
feed disabled and a visible audit banner. MSFT prices/volume were labeled synthetic;
AAPL was an actual recorded Yahoo sample. This is not a main-account trading test.
Observed chart/account layout, indicator toggle, BUY/SELL details, partial trades and history,
AI controls, decision rejection, backtest/chart/equity/trades, replay controls, missing data,
backend interruption/recovery and responsive layout. No browser console errors were captured
in the focused check. A final symbol-switch error fix was verified after the main pass.

Current real text model: OpenRouter `nvidia/nemotron-3-ultra-550b-a55b:free`.
It returned 98.5/99.4 SMAs, unavailable feed, SELL 4 MSFT @ 110, cash 9440 and latest backtest 9440,
matching the retrieved records, and identified synthetic data. This verifies these facts,
not universal natural-language grounding. Earlier broad questions failed with incomplete
response and timeout. Audit requests allowed 60 seconds; normal timeout remains configurable.
[Answers and supplied context summaries](evidence/2026-11-30-final/chat-results.json).

Current real image model: OpenRouter `nvidia/nemotron-3.5-super-vl:free`. The actual
chart PNG, not textual OHLC, was transmitted. The corrected answer identifies SIMULATED,
visible markers/volume and uncertainty. Some visual descriptions and a timestamp in the
first answer were inaccurate; visual interpretation is never used to place trades.
[Image](evidence/2026-11-30-final/browser-chart.png),
[transmission](evidence/2026-11-30-final/vision-transmission.json),
[answer](evidence/2026-11-30-final/vision-answer.txt).

Voice uses OpenAI `gpt-realtime-2.1`, native WebRTC, backend-only key, read-only context,
bounded sessions and heartbeat/hangup cleanup. [Actual prior user confirmation](evidence/2026-11-29-voice-permission/user-verification.json)
is separate from mocked audio tests and current idle-panel inspection. A connected session
and audible reply do not independently establish the exact spoken question's interpretation.

Screenshots: [desktop/account](evidence/2026-11-30-final/browser-chart-account.jpg),
[signals/volume](evidence/2026-11-30-final/browser-signals-volume.jpg),
[backtest/equity/trades](evidence/2026-11-30-final/browser-backtest.jpg),
[chat](evidence/2026-11-30-final/browser-chat.jpg),
[replay](evidence/2026-11-30-final/browser-replay-completed.jpg),
[390 px layout](evidence/2026-11-30-final/browser-mobile.jpg).

## Actual revised approaches and generated code

1. Browser capture called a synthetic chart LIVE because it inherited the workspace mode.
   The captured image and model's own description exposed the error. MarketChart now labels
   simulated/recorded data from candle provenance and always includes stored modes. Generated
   code in [MarketChart.vue](../frontend/src/components/MarketChart.vue):

   ```js
   const provenance=[...new Set(props.candles.map(row=>row.data_mode))]
   const mode=metadata.mode==='replay'?'replay':provenance.includes('simulated')?'simulated':provenance.includes('recorded')?'recorded':metadata.mode
   ```

   Five regression cases and a new real capture verified the correction. The pre-fix image,
   metadata and interpretation remain in the evidence directory.
2. Broad chat exhausted 1500 tokens. ChatProvider now uses 6000 tokens while decisions retain 1500;
   timeout/response/JSON checks remain. A subsequent timeout and later successful concise
   answers remain visible, so the change is not presented as eliminating provider failures.
3. SPY's backtest error remained visible after switching to MSFT. Clear errors on selection
   changes and ignore late failures from a previous selection; preserve successful saved
   results under their own original labels. Regression tests and browser recheck passed.
4. A full local clone stalled and was interrupted. A shared-object full checkout completed;
   a sparse runtime checkout also succeeded. No repository history was changed.

## Clean setup, security and hosted CI

Use README installation/startup instructions and `backend/.env.example`. Python 3.13 and
Node 24 match this audit; exact backend lock and `npm ci` reproduce the dependencies.
Market settings are exported process variables. Optional text/vision/audio settings also
read ignored backend/.env; never put keys in frontend configuration. Text needs
OPENROUTER_API_KEY/MARKETPULSE_AI_MODEL; vision also MARKETPULSE_VISION_MODEL; native
audio needs OPENAI_API_KEY and a supported realtime model. Restart after config changes.

Backend: `cd backend && ../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
Frontend: `cd frontend && npm run dev`. Open localhost 5173. SQLite initializes automatically;
both automations default OFF in a new DB. Set MARKETPULSE_FEED_ENABLED=false for offline
startup/replay. No provider key is required merely to start the app or run deterministic tests.

Fresh current-source startup initialized its DB, returned healthy status, accepted a market
WebSocket and exposed disabled/unconfigured optional services. The clean committed checkout
also returned healthy status and a new 10000 account. Its commit is Part 4.2; checking out the
uncommitted Part 4.3 version is impossible until publication is authorized.
[Fresh-source result](evidence/2026-11-30-final/fresh-start.json),
[committed-checkout result](evidence/2026-11-30-final/committed-checkout-startup.json).

No current tracked database/.env/dependency directories or configured credential values
were found in tracked/unignored text. This is a current-file scan, not exhaustive historical
secret analysis. [Security scope/result](evidence/2026-11-30-final/security.json).
`npm audit` reports 4 moderate advisories through @vue/test-utils→js-beautify→glob/editorconfig/
minimatch. Compatible `npm audit fix` changed nothing; no forced dependency overrides were
applied. These are development dependencies, but remain unresolved audit findings.

GitHub push run [44446611658](https://github.com/FetrowSchool/Marketpulse/actions/runs/44446611658)
completed successfully for `9d1d3d381062e1f74aa79706c82f3821ea9fdc28`; an earlier run was
canceled. The local workflow is identical, triggers pushes/PRs/manual dispatch, uses locks,
runs backend/reference/frontend/build checks and disables Yahoo. No current Part 4.3 hosted
result is claimed. [Retrieved remote status](evidence/2026-11-30-final/github-runs.json).

## Remaining requirements and limitations

- Full real observation→confirmed crossover→real model→agreement→automatic paper fill
  remains unverified. Current short capture cannot satisfy 51 completed candles; do not bypass
  freshness/history guards to manufacture a demonstration.
- Real audio is user-confirmed from November 29; exact microphone content, semantic response
  and physical mute/unmute were not independently measured. No new audio session this audit.
- Provider availability/latency/model errors, quote-only volume limits, incomplete calendar/
  coverage, simplified zero-fee/slippage fills, and local single-process security remain.
- Current-source fresh install succeeded, but no published Part 4.3 checkout/hosted CI exists.
- Report/submitted hash/accessibility of a 30–60 second Part 4.3 demonstration/process video
  remain future submission work. Existing report was left byte-for-byte unchanged.
- No requested feature is identified as wholly unimplemented; the gaps above are verification,
  dependency and submission gaps. They prevent an unconditional “fully complete” claim.
