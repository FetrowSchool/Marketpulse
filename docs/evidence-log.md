# Implementation evidence log

## Entry template
- Entry ID / date / author:
- Stage and goal:
- User prompt or concise faithful summary (link original where available):
- Coding tool / editor / known model (unknown if unavailable):
- Files created or changed:
- Implementation summary:
- Design decisions and alternatives:
- Validation commands / environment:
- Actual results (counts, exit codes, failures; no inferred passes):
- Failure, diagnosis, corrective action, recheck:
- Limitations / unresolved items:
- Human review / supporting artifacts:

## MP-001 — 2026-11-08 — Part 4.1 foundation
- Prompt: build MarketPulse with Vue/Vite and Python/FastAPI/SQLite; preserve raw,
  constructed, and provider candle observations and revisions; implement health,
  honest empty dashboard, documentation, and tests. No Yahoo integration, indicators,
  trading, AI/audio, or report.md.
- Tool: Codex desktop coding agent; GPT-6 family indicated by environment, exact
  deployed variant unavailable. Shell and web tools; no subagents.
- Generated files: README.md, AGENTS.md, AI-USE.md, design.md, .gitignore;
  backend application/config/routes/services/schema/tests/dependency files;
  frontend application/styles/config/tests/dependency files; docs architecture,
  database, and evidence log. Repository file inventory can be checked with `git status`.
- Decisions: one append-only observations table; separate observation versus candle
  identity; canonical UTC; transactionally allocated revisions; content-based duplicate
  suppression; ingest ID order for deterministic replay; disabled UI controls and
  no invented market data. No deployment requested for this local university project.
- Reference checks: official Vite/Vue setup and FastAPI testing/lifespan/CORS docs.
  https://vite.dev/guide/ ; https://vuejs.org/guide/quick-start ;
  https://fastapi.tiangolo.com/tutorial/testing/ ;
  https://fastapi.tiangolo.com/advanced/testing-events/ ;
  https://fastapi.tiangolo.com/tutorial/cors/ .
- Initial failure: sandbox Python dependency download could not resolve pypi.org;
  rerun requested with network permission. npm installation also subject to network checks.
- Validation results: completed; measured outcomes follow below.
- Limits: no provider feed, real chart library, WebSocket transport, timed replay UI,
  ingestion HTTP endpoint, or future-stage functionality. Synthetic tests are labeled
  simulated and are never displayed in the dashboard.

### Validation and corrective actions
- Environment: Python 3.13.15, Node 24.20.0, npm 11.19.0; SQLite is Python's bundled SQLite.
- Dependency download: initial pip and npm attempts failed with sandbox DNS errors.
  Network-authorized retries installed successfully. Exact Python environment is in
  `backend/requirements-lock.txt`; frontend uses `frontend/package-lock.json`.
- Initial workspace backend command: `cd backend && ../.venv/bin/python -m pytest -q`:
  **23 passed**, exit 0, with one StarletteDeprecationWarning about httpx TestClient.
- Initial workspace frontend command: `cd frontend && npm test && npm run build`:
  **3 tests passed**, production build succeeded, exit 0.
- npm audit initially reported 8 vulnerabilities (6 moderate, 2 critical).
  Updated Vitest from 3.2.x to 5.1.0 and reinstalled Vue Test Utils 2.4.6.
  `npm audit fix` then exited 1 with **4 moderate** advisories remaining in
  glob/minimatch and dependent js-beautify/editorconfig. No critical advisories remained.
  These are development/test dependencies; no forced transitive major overrides were applied.
- Preview attempts in the workspace stalled or failed with filesystem timeouts
  reading Vite runtime files and Python virtual-environment files. Interrupted owned
  attempts; an early browser navigation returned connection refused. This did not
  invalidate the completed initial tests, but required independent runtime verification.
- Copied application source, tests, config, and lockfiles to
  `/private/tmp/marketpulse-verification`, excluding dependencies, generated data,
  and caches, and installed the same dependencies there. No source edits were made
  in the verification copy. Final checks:
  - `cd /private/tmp/marketpulse-verification/frontend && npm test && npm run build`:
    **3 passed** under Vitest 5.1.0; Vite 7.3.7 production build succeeded, exit 0.
  - `cd /private/tmp/marketpulse-verification/backend && ../.venv/bin/python -m pytest -q`:
    **23 passed, 1 warning**, exit 0. The warning is the same Starlette/httpx deprecation.
  - Temporary Vite startup first failed with sandbox bind EPERM; network-authorized
    startup succeeded on 127.0.0.1:5173. Temporary Uvicorn initialized SQLite and
    started successfully on 127.0.0.1:8000.
  - Authorized HTTP request to the frontend returned **200**. Through Vite's proxy,
    `/api/health` returned `{"status":"ok","database":"connected","version":"0.1.0"}`.
  - Codex in-app browser accessibility and screenshot inspection verified the dark
    desktop dashboard, backend available/database connected, no market data state,
    and disabled symbol/replay controls. No mobile browser screenshot was captured;
    responsive behavior is implemented in CSS but only desktop browser QA was performed.
- No market provider connection was used. No deployment or report.md was created.
- Remaining limitations: development dependency advisories, the test-client warning,
  and workspace filesystem timeouts. Future data feed/chart/replay transport work
  remains out of scope for this foundation.
- Source consistency: recursive diff of backend app/tests and frontend src/tests,
  plus comparisons of frontend package.json, package-lock.json, and vite.config.js,
  exited 0 with no differences between workspace and verification copy.
- Teardown: stopped the owned temporary Vite and Uvicorn processes and closed the
  temporary browser tab after verification; startup commands remain in README.

### Created file inventory
```text
.gitignore
AGENTS.md
AI-USE.md
README.md
design.md
backend/.env.example
backend/requirements.txt
backend/requirements-lock.txt
backend/pytest.ini
backend/app/__init__.py
backend/app/config.py
backend/app/main.py
backend/app/schema.sql
backend/app/routes/__init__.py
backend/app/routes/health.py
backend/app/services/__init__.py
backend/app/services/database.py
backend/tests/conftest.py
backend/tests/test_database.py
backend/tests/test_health.py
frontend/index.html
frontend/package.json
frontend/package-lock.json
frontend/vite.config.js
frontend/src/main.js
frontend/src/App.vue
frontend/src/style.css
frontend/tests/App.test.js
docs/architecture.md
docs/database.md
docs/evidence-log.md
```


## MP-002 — 2026-11-08 — Yahoo streaming and backend observation processing
- Prompt summary: inspect the project and follow AGENTS.md; implement yfinance
  streaming for AAPL/MSFT/NVDA/SPY with configurable active symbol, normalization,
  source-time candles, feed freshness, persistence, validated market REST endpoints,
  deterministic tests and a separate real Yahoo attempt. No historical polling
  substitution, frontend charting, broadcasting, trading, indicators, AI/audio, or report.md.
- Tools: same Codex desktop agent (GPT-6 family indicated by environment, exact
  deployed variant unavailable); shell and primary-source web lookups. No subagents,
  additional editor, browser changes, credentials, or model switches.
- Inspected existing AGENTS.md, services, schema, configuration, routes, tests,
  README/design/database/architecture documentation before changes. Updated the
  AGENTS scope restriction to match the user's explicit new provider authorization.
- Initially yfinance was not installed in the verification environment. Installed
  **1.8.0**, inspected its AsyncWebSocket implementation and PricingData fields,
  then pinned that exact package and regenerated the Python environment lock.
  The project virtual-environment dependency installation also completed successfully.
- Primary references: yfinance streaming API at
  https://ranaroussi.github.io/yfinance/reference/yfinance.websocket.html ; source at
  https://github.com/ranaroussi/yfinance/blob/main/yfinance/live.py ; schema at
  https://github.com/ranaroussi/yfinance/blob/main/yfinance/pricing.proto .
- Decisions: public yfinance subscribe/close with an isolated version-pinned private
  receive/decode seam, because public listen owns a fixed-delay retry loop and can
  swallow failures. MarketPulse owns capped exponential reconnects and cancellation.
  There is no historical-data polling fallback or application market WebSocket server.
- Normalization: original decoded provider dictionary retained; source time uses
  epoch milliseconds and canonical UTC; receipt captured before database waiting;
  missing OHLCV stays missing. Symbol id is not an event identity. Canonical full
  decoded-payload hashes deduplicate retransmissions without collapsing different
  messages at the same timestamp. Provider event identity is explicitly unavailable.
- Candles: UTC source-time quote buckets, effective latest raw revisions, ingest-ID
  tie-break, preserved raw-ID lineage, incomplete until end, timer completion, late
  historical corrections, and no completion regression after clock rollback.
  No gaps are filled and no day-volume/last-size conversion is invented.
- Persistence: existing append-only schema retained, source-time index added
  idempotently; raw quote plus resulting candle commit/rollback together. No schema
  migration or destructive initialization was needed. Database failures stop the feed
  and are visible separately from connection failures.
- Status: separate source age and valid-observation receipt age, source high-water,
  transport/attempt/error counters, conservative delayed/unverified provenance. Clock
  windows qualify regular-session status, while holidays, early closes and overnight
  calendars remain unverified. No undocumented market_hours mapping was assumed.

### Verification and actual failures
- Environment: Python 3.13.15, Node 24.20.0, npm 11.19.0, yfinance 1.8.0.
- Offline tests first passed **71 tests**. Added further coverage for installed
  protobuf decode, timeout cleanup, captured-provider replay, completion monotonicity,
  all supported symbols, and enabled FastAPI lifespan with an injected synthetic stream.
- An intermediate pytest invocation started before its source-copy command finished;
  it failed collection with four ImportErrors while market_repository.py was partially
  copied. Corrected the validation sequencing, waited for copy completion, and reran.
  No application import failure remained. A subsequent run passed 79 tests before
  the final enabled-lifespan regression was added.
- Final command in `/private/tmp/marketpulse-verification/backend`:
  `../.venv/bin/python -m pytest -q` → **80 passed, 1 warning in 1.13s**, exit 0.
  Warning: Starlette TestClient's existing httpx deprecation; not a failed test.
- Frontend regression in `/private/tmp/marketpulse-verification/frontend`:
  `npm test && npm run build` → **3 passed**, Vitest 5.1.0; Vite 7.3.7 production
  build succeeded, exit 0. No frontend source/config changes were made this stage.
- The original project environment again stalled reading files. Its requested
  `cd backend && ../.venv/bin/python -m pytest -q` attempt produced no test result
  before interruption. Final validation used an isolated source copy with the same
  locked dependencies; no pass is claimed for the stalled workspace attempt.
- Recursive source comparisons were used to verify copied application/tests match
  the workspace; final comparison outcome is appended after this entry.

### Real-provider evidence (separate from tests)
The probe used a temporary SQLite database, a 30-second window, AAPL, and at most
two connection attempts. Real network access was explicitly requested by the user.
1. Sandboxed attempt: DNS failure; zero subscriptions/observations. Evidence:
   `docs/evidence/yahoo-sandbox-failure-2026-11-08.json`.
2. Network-authorized attempt: SSLCertVerificationError (Python local issuer trust
   store); zero subscriptions/observations. Evidence:
   `docs/evidence/yahoo-tls-failure-2026-11-08.json`.
3. Network-authorized retry with SSL_CERT_FILE selecting the installed certifi CA
   bundle: **one successful subscription, one actual Yahoo AAPL observation, zero
   rejected messages**, raw row persisted and local candle revision 1 constructed;
   timer appended complete revision 2. No certificate verification was disabled.
   Source timestamp: `2026-11-09T02:48:48.000000Z`; backend receipt:
   `2026-11-09T02:48:50.131759Z`. This was November 8, 2026 at approximately
   9:48 p.m. America/New_York, outside regular trading hours. Evidence:
   `docs/evidence/yahoo-stream-2026-11-08.json`.
- These JSON files preserve the actual probe output at capture time. The early probe
  field `successful_live_observations_verified=true` means an observation really
  arrived over the provider stream, **not** that exchange real-time entitlement or
  an active trading session was verified. That capture separately records
  `realtime_entitlement_verified=false`, `data_mode=delayed`, and status delayed.
  The probe CLI was subsequently clarified to separate provider observation verification
  from fresh-live-data verification. Status session wording was also clarified to
  regular-session weekend closure rather than assuming all overnight feeds are closed.
- Preserved the decoded quote in `backend/tests/fixtures/yahoo_recorded_quote.json`.
  Its offline replay explicitly uses data_mode recorded. Synthetic test messages are
  documented as simulated, and no offline test calls Yahoo. The real-provider probe
  is a separate script, not a pytest dependency. No invented stock prices are used.

### Created or changed files
- backend/app/services/normalization.py (new)
- backend/app/services/candles.py (new)
- backend/app/services/market_repository.py (new)
- backend/app/services/yahoo_stream.py (new)
- backend/app/services/market_data.py (new)
- backend/app/routes/market.py (new)
- backend/scripts/verify_yahoo.py (new)
- backend/tests/test_market_processing.py (new)
- backend/tests/test_market_service.py (new)
- backend/tests/test_market_api.py (new)
- backend/tests/fixtures/yahoo_recorded_quote.json (new)
- docs/evidence/yahoo-stream-2026-11-08.json (new)
- docs/evidence/yahoo-sandbox-failure-2026-11-08.json (new)
- docs/evidence/yahoo-tls-failure-2026-11-08.json (new)
- backend/app/services/database.py; backend/app/schema.sql; backend/app/config.py;
  backend/app/main.py; backend/tests/conftest.py; backend/.env.example;
  backend/requirements.txt; backend/requirements-lock.txt (updated)
- README.md; AGENTS.md; design.md; docs/architecture.md; docs/database.md;
  docs/evidence-log.md; AI-USE.md (updated)

### Remaining limits and review
- Only AAPL was exercised against the actual provider. Other supported symbols are
  covered offline; no guarantee of provider uptime, licensing/entitlement, or full tape.
- Source identity is a content fingerprint because Yahoo supplies no unique event
  sequence; identical separate events and undocumented corrections are ambiguous.
- Candle OHLC describes received quotes only; volume remains NULL. There is no gap
  recovery, full exchange calendar, split/adjustment policy, or provider-candle ingestion.
- Adapter private seams require reinspection before a yfinance upgrade. The source-mode
  confirmation option must never be enabled merely because a socket connects.
- Frontend feed labels remain static placeholders; only health is wired there. Use
  `/api/market/status` for actual feed status. No chart or broadcast code was added.
- Existing frontend development dependency advisories from MP-001 and the backend
  test-client deprecation remain; no newly invented audit or remediation claim is made.
- No report.md, later-stage features, deployment, or trading actions were created.
- Final source consistency check: recursive comparisons of backend app, tests, and
  scripts (excluding __pycache__), plus requirements and requirements-lock files,
  exited 0 with no differences between workspace and verification copy.
- The stalled workspace pytest process was interrupted during pytest module imports,
  before collection (exit 130); it was not counted as a test pass or application failure.
  All real-provider probes exited after cleanup, and no verification server was left running.

## MP-003 — 2026-11-08 — FastAPI-to-Vue WebSocket integration
- Prompt summary: inspect and preserve the existing implementation; broadcast committed
  Yahoo observations/candle revisions at /ws/market, support multiple clients and validated
  symbol selection, distinguish browser and Yahoo connectivity, preserve last-known data
  during failures, add deterministic tests and attempt real-provider full-pipeline verification.
  No candlestick visualization or later-stage features.
- Tools/models: same Codex desktop agent (exact deployed model variant unavailable), shell
  execution, primary-source web lookup, Codex in-app browser. No subagents/model switch,
  additional editors, AI APIs, credentials, or chart-generation tools were used.
- Inspected AGENTS.md, app factory, persistence, provider lifecycle, normalizer/candle
  design, database documentation, Vue dashboard, Vite config, and existing tests before edits.
  The user's explicit scope now authorizes broadcasting; AGENTS.md was updated accordingly.
- References checked: FastAPI WebSockets and testing documentation,
  https://fastapi.tiangolo.com/advanced/websockets/ and
  https://fastapi.tiangolo.com/advanced/testing-websockets/ ; browser WebSocket semantics,
  https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API/Writing_WebSocket_client_applications .

### Implementation and decisions
- One yfinance socket per application process subscribes to the four supported stocks once
  per provider session. Browser subscriptions are independent backend filters, never Yahoo
  connection creation. This eagerly captures the small universe; active_symbol remains the
  default API/UI selection. Source/receipt times and freshness are tracked independently
  for each stock; connection/retry counters remain shared.
- Repository post-commit hooks publish serialized committed rows, including timer completion.
  Raw/candle rollback emits no events, raw duplicates emit no new record broadcasts, and
  snapshots do not write observations. SQLite schema and immutable-record policies remain.
- MarketSocketHub schedules fanout from persistence threads onto the event loop. Separate
  128-frame queues/senders keep slow/disconnected clients from blocking ingestion. Origin
  checking is explicit because HTTP CORS does not protect WebSocket handshakes.
- JSON envelope schema version 1 supports connection_status, market_observation,
  candle_update, candle_completed, feed_status and error, retaining row identity/revision,
  original timestamps, interval/completion, source age, provenance and feed status.
  Full protocol/limits/close semantics are documented in docs/websockets.md.
- Increasing per-client request IDs guard symbol switches; queued old subscriptions are
  discarded and the browser rejects wrong-symbol/old-generation frames. Reconnection
  restores latest persisted snapshots, not an automatic history replay.
- Reusable browser transport uses same-origin ws/wss, 10-second connect/idle checks,
  capped 0.5–15 second exponential waits and eight retries per unstable run. A stable
  open connection resets the budget after 10 seconds; manual reconnect is available.
- Vue displays selected stock, last price, original source and backend receipt timestamps,
  increasing source age, local candle revision/completion metadata, backend health, and
  separate browser/Yahoo transport states. Late prices cannot regress latest source time.
  Prices remain explicitly last known/noncurrent during delayed/stale/disconnected states.
  Recorded/simulated provenance remains labeled. No USD/currency or interval volume is guessed.

### Automated tests and corrective actions
- All automated connections are mocked/in-process. Synthetic quotes in the WebSocket/UI
  tests are test-only; the existing recorded-provider fixture is replayed offline. Tests
  never open Yahoo connections.
- Initial backend run: **88 passed, 5 failed**. Five new WebSocket tests failed during
  Starlette TestClient context teardown with CancelledError. Session cleanup awaited tasks
  under an already-cancelled AnyIO scope. Corrective action: cancellation-shield the
  cleanup, cancel/await reader/writer tasks, then remove/close the client. The 13-test
  WebSocket subset passed after the fix. Additional tests checked a departing client's
  isolation and independent per-symbol source ages; binary frames now get safe errors.
- Final backend command in /private/tmp/marketpulse-verification/backend:
  `../.venv/bin/python -m pytest -q` → **95 passed, 1 warning in 1.23s**, exit 0.
  Warning remains the existing Starlette/httpx TestClient deprecation.
- Frontend command in /private/tmp/marketpulse-verification/frontend:
  `npm test && npm run build` → **8 passed** across two test files; production build
  succeeded, exit 0. Tests cover generation filtering, all supported record/status/error
  handling, capped retries/exhaustion, timeouts/cleanup, feed rendering, stale/last-known
  labeling, distinct timestamps, symbol switching, late prices, and preserved health behavior.
- Verification used the same isolated working copy strategy as MP-002 because the project
  virtual-environment file reads have stalled. Source was copied completely before checks;
  recursive comparisons of backend app/tests and frontend src/tests/config are recorded below.
  No successful workspace-virtualenv test execution is invented for this stage.

### Actual provider and browser verification
- Started a local Uvicorn server with a separate SQLite file at
  /private/tmp/marketpulse-ws-stage-live.sqlite3, the existing certifi trust bundle, TLS
  verification enabled, and real Yahoo streaming. Started the Vue/Vite dev server.
  This runtime used no synthetic or recorded test fixture injection.
- Dashboard readiness check returned HTTP **200**.
- Ran `../.venv/bin/python scripts/verify_market_socket.py --url
  ws://127.0.0.1:5173/ws/market --seconds 30 --output /private/tmp/marketpulse-ws-pipeline.json`
  with authorized network access, separate from pytest.
- Actual result: **provider_to_sqlite_to_websocket_verified**. Received two connection
  control messages, 18 status messages, one AAPL market_observation and one candle_update.
  The quote was a new committed event (not a snapshot); SQLite observation ID 33 matched
  all record fields returned over the WebSocket, checked through the REST database read.
- Actual source timestamp: **2026-11-09T04:23:10.000000Z**; backend receipt:
  **2026-11-09T04:23:11.680793Z**; WebSocket enqueue:
  **2026-11-09T04:23:11.684872Z**. This was November 8 at about 11:23 p.m.
  America/New_York. Full untouched capture is
  docs/evidence/market-websocket-pipeline-2026-11-08.json.
- Source provenance was delayed/unverified, provider transport connected, one successful
  Yahoo connection, and regular/overnight session qualification remained explicit. This
  proves the actual provider-to-browser-facing transport path, not exchange entitlement
  or active regular trading. Candle volume remained NULL.
- Codex in-app browser inspected the Vue dashboard at the same Vite origin. It showed
  browser socket Connected and Yahoo Delayed, then an actual AAPL price (344.85) with
  source **2026-11-09T04:23:30.000000Z**, receipt **2026-11-09T04:23:31.708842Z**,
  source age increasing, candle metadata `1m · incomplete · r2`, and LAST KNOWN · NOT
  CURRENT. These were real observations arriving during inspection, not invented prices.
  The chart remained a placeholder. Screenshot/accessibility inspection confirmed rendering.
- Real new-event WebSocket push and actual Vue receipt were verified; automated multi-client,
  switching, shutdown and network-failure scenarios remained mocked. No successful live
  market entitlement or unperformed browser switching/failure check is claimed.

### Files created/changed
- New: backend/app/services/market_socket.py; backend/app/routes/market_socket.py;
  backend/tests/test_market_socket.py; backend/scripts/verify_market_socket.py;
  frontend/src/services/marketSocket.js; frontend/tests/marketSocket.test.js;
  frontend/tests/socketFixture.js; docs/websockets.md;
  docs/evidence/market-websocket-pipeline-2026-11-08.json.
- Updated: backend/app/main.py; backend/app/services/market_data.py;
  backend/app/services/market_repository.py; backend/app/services/yahoo_stream.py;
  backend/tests/test_market_service.py; backend/requirements.txt (explicit AnyIO dependency,
  already present in the locked environment); frontend/src/App.vue; frontend/src/style.css;
  frontend/vite.config.js; frontend/tests/App.test.js; README.md; AGENTS.md; design.md;
  docs/architecture.md; docs/database.md; docs/evidence-log.md; AI-USE.md.

### Remaining limits
- In-memory fanout is single-process. Use one Uvicorn worker; no distributed broker,
  authenticated public hosting, or exactly-once WebSocket/replay protocol was added.
- Disconnection may skip intermediate updates; latest snapshots restore state and REST
  preserves history. Consumers must use IDs/source time/revision, not assume wire order.
- Existing yfinance private-seam/version restriction, missing full exchange calendars,
  content-derived provider identity ambiguity, quote-only candles and unavailable volume remain.
- Browser reconnection exhaustion requires manual retry or reload. Provider retry exhaustion
  retains the existing backend-restart policy. No fake quote is generated for either failure.
- No chart visualization, trading, indicators, AI/audio, deployment, or report.md was created.
- Final source comparison exited 0 with no differences for backend app/tests and frontend
  src/tests/Vite configuration between workspace and the tested verification copy.
- Verification servers were stopped after inspection. The separate live verification database
  remains outside the project in /private/tmp; no runtime database or secrets were added to Git.

## MP-004 — 2026-11-08–09 — Visual market workstation
- Prompt summary: inspect/preserve MarketPulse; add reusable TradingView Lightweight
  Charts candlesticks and aligned volume, source-backed live/revision handling, historical
  initialization without races, professional responsive information panels, tests, actual
  browser inspection and documentation. No random/generated market data, simulated trading,
  indicators, AI/audio or functioning replay controls.
- Tools/model: continued with the same Codex desktop agent (exact variant unavailable),
  shell, primary TradingView documentation and Codex in-app browser. No subagents,
  additional editors/model switches, credentials, image generation or hosting deployment.
- Inspected AGENTS.md, Vue dashboard/socket service/tests/styles, candle REST routes and
  persistence before editing. Existing database/identity documentation informed the merge
  strategy. AGENTS scope now includes the user's explicitly authorized visualization.
- Consulted TradingView series/pane/attribution documentation and installed package metadata.
  Installed **lightweight-charts 5.2.1** (and fancy-canvas 2.1.0) and updated the npm lock.
  npm installation reported **4 moderate advisories** in the existing dependency tree;
  no forced package upgrades or invented clean-audit result is claimed.

### Design decisions and implementation
- Reusable MarketChart.vue owns native canvas/series lifecycle, axes, UTC time, two aligned
  panes, loading/empty/error states, attribution and ResizeObserver cleanup. The renderer
  adapts backend candle rows to actual CandlestickSeries and HistogramSeries APIs.
- Vue never builds OHLC from raw prices. Raw observations update the information panel;
  committed backend candle events update chart OHLC/completion/revision. SQLite remains
  authoritative and append-only. No candle or price is synthesized to fill the display.
- One stable identity includes symbol/source/type/mode/producer ID/interval/opening. Only
  higher revisions within that identity replace earlier state. Different producer branches
  at one time slot are not summed; latest committed ID selects the displayed row.
- HTTP history and WebSocket events share one revision book. Selection aborts/invalidates
  previous fetch generations, clearing old context; stale responses cannot overwrite new
  live revisions. Subscription acknowledgments trigger catch-up history loads. The visible
  window is bounded to 1000 openings, and rows are sorted in UTC before plotting.
- Current/latest bars use incremental update; existing historical revisions use the
  library's supported update(bar,true). New older time points/window removals use sorted
  setData with visible time range preservation. Fitting is initial/manual, not every tick.
- A histogram bar requires reliable interval volume metadata and a finite nonnegative
  value. Current Yahoo quote candles have NULL volume; their pane contains whitespace
  points, not fake zero bars, and a visible unavailable explanation. No day-volume or
  last-size conversion is performed.
- Backend symbols metadata now includes active_interval so the UI starts on the configured
  interval. Other supported intervals can show saved history, clearly marked saved-only
  when the backend is constructing a different interval. No resampling/provider polling
  or extra Yahoo connections were added.
- The responsive workstation shows latest quote or an explicitly labeled saved candle
  close, supplied provider change, UTC source/receipt, increasing age, provenance,
  completion/revision, and separate browser/provider/health states. Receipt values are
  cached independently so late updates remain available through disconnection. Change
  numbers are rounded for presentation only; original provider values are preserved.

### Automated checks (mocked/offline)
- Final backend command, in /private/tmp/marketpulse-verification/backend:
  `../.venv/bin/python -m pytest -q` → **95 passed, 1 warning in 1.16s**, exit 0.
  The warning remains the existing Starlette/httpx TestClient deprecation.
- Final frontend command, in /private/tmp/marketpulse-verification/frontend:
  `npm test && npm run build` → **21 tests passed** in five test files (591ms),
  production Vite build succeeded (370ms), exit 0.
- Tests exercise chart construction/panes/initial sizing/resize, real series adapter
  calls through mocks, historical loads, live-before-HTTP races, ignored stale/duplicate
  revisions, completion, supported older-point updates, unseen late insertion,
  symbol/interval isolation, missing/reliable volume contracts, recorded-mode display,
  source/receipt retention during failure, feed states and preserved existing behavior.
- Frontend data fixtures are explicitly synthetic and test-only, including recorded-mode
  rendering cases. Backend's existing captured-provider replay remains an offline test.
  None of the automated tests claims a real Yahoo connection.
- As in preceding stages, tests/build used the matching temporary source copy to avoid
  the known workspace runtime-file stalls. No unexecuted workspace test pass is claimed.
  Source/lock comparisons are recorded below after completion.

### Actual browser/provider checks and visible correction
- Started local Uvicorn with TLS verification enabled and the installed certifi CA bundle;
  reused the separate real-provider SQLite store from MP-003. No test fixture or random
  market data was injected. Started Vite; readiness returned HTTP 200.
- Actual browser initially showed **8 saved AAPL candles** and the original last-known
  source/receipt timestamps while awaiting a new provider observation. Subsequent real
  Yahoo traffic advanced to 10, 15, 17 and 18 saved/received candles during inspection,
  updating OHLC, provisional state/revision, latest price and source/receipt metadata.
- Explicit desktop QA used a temporary **1440×1000** viewport because the default side
  panel is narrow. Initial native-canvas inspection exposed excessive blank space until
  Fit view was clicked. Corrective action: initialize the chart with measured width/
  height, then resize explicitly via ResizeObserver, instead of fitting before async
  autoSize resolved. Reloaded and confirmed corrected automatic first-history fitting;
  added initial-size/resize regression assertions and reran frontend tests/build.
- Also made unavailable-volume label visible above the native canvas and formatted
  provider float change values readably, preserving original stored values. A deliberate
  late-receipt regression assertion verifies receipt retention through a socket failure.
- Browser controls: selected **MSFT**, verified title/price/OHLC/history switched without
  AAPL contamination; exercised Fit view; selected **5m**, observed zero saved candles
  and the explicit saved-only/live-backend-1m explanation; reloaded the configured AAPL
  1m view and verified live updates continued. No fake alternate-interval bars appeared.
- Before interruption, browser showed AAPL source **2026-11-09T04:56:37.000000Z**,
  receipt **2026-11-09T04:56:40.679724Z**, price 344.51, 17 candles, and incomplete
  current candle revision 3. Native chart inspection showed no chart error overlay;
  the browser console error query at that point returned an empty list.
- Saved the real REST candle response to **docs/evidence/market-chart-candles.json**.
  It contains **18 AAPL 1m candles**; latest row ID **1563**, opening
  **2026-11-09T04:57:00.000000Z**, source **2026-11-09T04:57:08.000000Z**, receipt
  **2026-11-09T04:57:10.661204Z**, revision **2**, complete **false**, close **344.53**,
  volume **null**. These are actual backend records, not fabricated examples.
- Stopped the backend deliberately. Browser displayed Reconnecting, Yahoo Disconnected,
  unavailable backend health and a visible retry control, while retaining **18 candles**,
  last price **344.53**, the source/receipt above and last-known/noncurrent labeling.
  The final quote arrived between the earlier screenshot and shutdown; data was retained,
  not frozen at an invented earlier price.
- Restarted the same backend/database. Without manual reconnect/reload, the browser
  returned to Connected, health Available and Yahoo Delayed, and advanced to **20 candles**
  with a genuine new quote **344.55**, source **2026-11-09T04:59:18.000000Z**, receipt
  **2026-11-09T04:59:20.802915Z**, raw observation ID **1696**. No data-generation or
  history-overwrite workaround was used. Real-time entitlement/session activity remains
  unverified; the data stayed delayed and LAST KNOWN · NOT CURRENT.
- Reset the temporary viewport to the normal approximately **630px** side-panel width.
  Inspected the responsive stacked chart/information layout and saved its screenshot;
  no phone-specific viewport or separate physical-device test is claimed. Closed the
  temporary browser tab after verification.
- Screenshots: **market-chart-desktop.png**, **market-chart-disconnected.png**,
  **market-chart-recovered.png**, **market-chart-responsive.png**, all under docs/evidence/.
  Native browser updates, controls and interruption/recovery were verified with real
  provider data. Exhaustive historical revision/race/volume-contract edge cases were
  tested with deterministic mocks, not claimed as separate live-provider events.

### Files created/changed
- New: frontend/src/components/MarketChart.vue;
  frontend/src/services/candleBook.js, candleHistory.js, chartRenderer.js;
  frontend/tests/chartFixture.js, candleHistory.test.js, chartRenderer.test.js,
  MarketChart.test.js; frontend/THIRD-PARTY-NOTICES.txt; docs/charting.md;
  the four screenshot PNGs and market-chart-candles.json under docs/evidence/.
- Updated: frontend/src/App.vue; frontend/src/style.css; frontend/package.json;
  frontend/package-lock.json; frontend/tests/App.test.js; backend/app/routes/market.py;
  backend/tests/test_market_api.py; README.md; AGENTS.md; design.md;
  docs/architecture.md; docs/websockets.md; docs/evidence-log.md; AI-USE.md.

### Remaining limits
- Current Yahoo quote candles have no reliable interval volume. The histogram capability
  is implemented, but no real-provider volume bars are claimed or fabricated.
- Only the configured backend interval is constructed live; other interval selections
  retrieve available saved rows only. The display window is 1000 openings, without
  unlimited backfill or functioning replay controls.
- Existing provider identity ambiguity, incomplete feed coverage/calendars, unverified
  entitlement and single-process fanout remain. Charting does not turn partial quote
  coverage into an exchange trade tape or implement adjustments/indicators/trading.
- Existing dependency advisories and test-client deprecation are recorded without
  inventing remediation. No report.md, simulated trading, AI or audio was added.
- Final recursive comparisons exited 0 with no differences for frontend src/tests,
  frontend package/lock files, and backend app/tests between workspace and verification
  copy (Python caches excluded). The final code matches the tested and browser-served copy.
- Verification browser tab was closed and its viewport override reset. Owned Uvicorn/Vite
  servers were stopped after verification; the real-provider runtime SQLite file remains
  outside the repository under /private/tmp. No database or secret was added to Git.


## 2026-11-09 — Persistence verification and deterministic recorded replay

### Request and scope
- User requested integrity review, exact deduplication, append-only revision/late-arrival
  handling, deterministic recorded replay, full Vue controls, tests and browser evidence.
- Read AGENTS.md, docs/database.md and existing persistence, ingestion, candle, live
  transport and chart implementation before changes. Kept existing functionality and
  schema columns. No trading, indicators, AI/audio, data fabrication or report.md.

### Implementation and decisions
- Database observations remain immutable with source/type/symbol/provider identity,
  canonical UTC source/receipt timestamps, payload, provenance, revision and candle
  identity/completion. Existing unique constraints/transactions/triggers enforce writes.
- Added only an idempotent symbol/source/receipt/id index; no table rebuild or destructive
  migration. Added mode=ro/query_only readers and CLI integrity audit. Integrity checks
  are SQLite structure/FKs, revision contiguity, canonical UTC and hash length; no claim
  of reconstituting provider wire payloads or recomputing hashes after REAL coercion.
- Exact normalized content within observation identity deduplicates independently of
  receipt time. Same-price distinct identity/time/source/symbol/payload remains distinct.
  Stable-identity changed content appends a revision; old-content redelivery returns its
  original row. Yahoo's decoded-payload identity limitations remain documented.
- Known deterministic simulated late-arrival example: 100 at 15:00:30, 110 at 15:01:10,
  late 95 at 15:00:20, then 100 at 15:00:40. Earlier minute ends O95/H100/L95/C100,
  complete revision 4; current 110 candle stays unchanged. Both playback runs yield
  identical final state; no original observation/revision is overwritten.
- Replay snapshots MAX(id) and rows in a read-only transaction. Default order receipt
  UTC then ID; optional commit order ID handles wall-clock rollback. Source time builds
  candles. Prior as-of baseline excludes future revisions. No ingestion or write callback
  runs during playback. Per-socket monotonic controller supports controls and speed.
- Vue closes live transport/history on entry, uses separate replay transport/generations
  and revision book, then reloads current history/resubscribes on return. Recorded
  presentation label never overwrites original stored provenance. Missing interval volume
  stays missing. Sessions are bounded to 10,000 rows, chart window 1,000 openings.

### Commands, failures and actual automated results
- Tested a source-matched copy at /private/tmp/marketpulse-verification because workspace
  dependency reads have stalled in earlier work. Commands there:
  `cd backend && ../.venv/bin/python -m pytest` and
  `cd frontend && npm test && npm run build`.
- Initial replay integration frontend run: 7 failed / 16 passed. A local computed
  variable named mode shadowed the new replay mode ref, causing a temporal-dead-zone
  error; renamed it provenance. Subsequent run: 23 tests passed and build passed.
- Expanded backend run: 114 passed / 1 failed. Existing feed-disconnection test could
  consume a pre-transition queued unavailable status. It now waits for the disconnected
  transition instead of assuming the next status was generated after mutation.
- Final backend: **115 passed, 1 warning, 2.62s**, Python 3.13.15 / pytest 9.2.0.
  Existing Starlette/httpx test-client deprecation warning remains; it is not a replay failure.
- Added range/order/symbol/retry frontend regression: first run 23 passed / 1 failed
  because native datetime-local normalizes zero seconds away. Corrected the assertion
  to the equivalent minute-precision aware timestamp; no production workaround needed.
- Final frontend: **24 passed, 7 files, 679ms**; Vite production build passed (see final
  build result). Fixtures are explicitly simulated mocked connections, not live evidence.
- Coverage includes exact/same-price duplicates, metadata/revisions, late buckets,
  source/receipt/commit ordering and ties, frozen snapshots, as-of baseline, pause/resume,
  restart/stop/speed, read-only enforcement, repeated initialization/restart, unavailable
  Yahoo, live inserts excluded from loaded replay, original timestamps/provenance,
  frontend volume contract, generation/symbol isolation and lost replay transport reload.

### Genuine saved-provider verification and browser observations
- Used SQLite backup API to copy the existing prior-stage actual-provider database to
  /private/tmp/marketpulse-replay-verification.sqlite3. It contained **2,138 saved rows**.
  No synthetic market rows were inserted for this demonstration. Runtime databases stay
  outside Git. FEED_ENABLED=false ensured no Yahoo session was needed or attempted.
- Pre/post audit: SQLite integrity ok, 0 FK violations, 0 revision-gap groups, 0 invalid
  audited metadata rows. Ordered-row SHA-256 before/after was identical:
  `d3ed33d6519ce1b8887d214b7258c22154f39143b8791251bb802e9b896df35c`.
  JSON serialization is documented in evidence/replay-integrity.json. Compared backup
  rows directly to original saved DB too: exact equality. Replay wrote no duplicate rows.
- In-app browser opened real Vue/FastAPI via Vite. Initial Live showed connected browser,
  unavailable Yahoo/feed_disabled, saved last-known values. Entered Replay with AAPL 1m:
  default 04:48:02–05:03:02 UTC, **76 events**, snapshot #2138, prior baseline visible.
- Play emitted raw/candle rows, paused at 2/76. A later independent inspection still
  showed paused 2/76 with unchanged original timestamps/candle. Selected 100×, resumed;
  chart advanced through revisions and candle completion to **76/76 completed**, final
  record #2056 (constructed candle revision 2, close 344.33). The genuine saved data has
  delayed provenance; replay presentation was clearly recorded throughout.
- Restart began again from first rows/baseline; Stop reset to 0/76 and stopped. Symbol
  switch to MSFT loaded its independent **57-event** recording; returned to Live and
  observed browser Connected / Yahoo Unavailable with latest saved MSFT history.
  Re-entering Replay remained functional without Yahoo. No mixed-symbol candle was seen.
- Native date-time input `fill` timed out in browser automation; the visible field was
  inspected afterward. Manual browser time-range editing is **not claimed verified**.
  UTC range/order request serialization and server bounds are covered by deterministic
  automated tests. An ordering/load action was attempted, but arrival-order browser
  behavior is not claimed independently verified from the available UI evidence.
- Inspected rendered layout at normal ~630px and desktop 1440×1000. Chart, sidebar,
  controls, progress and labels were readable. Console warning/error inspection returned
  an empty list. Saved replay-paused.png, replay-completed.png and replay-live-restored.png
  under docs/evidence/. Reset viewport and closed temporary tab afterward.
- Current genuine Yahoo candles have **no reliable interval volume**, and browser showed
  the unavailable explanation. Reliable-volume rendering is verified with explicitly
  synthetic frontend fixtures only; no real-provider volume bars are claimed.
- A direct read-only repeat of the same genuine 76 records yielded byte-equivalent row
  lists on restart. No new live-provider verification was performed in this stage.

### Files and remaining limits
- New backend services/replay.py, routes/replay.py, scripts/verify_database.py and
  tests/test_replay.py; new frontend services/replaySocket.js, tests/replaySocket.test.js
  and tests/ReplayApp.test.js. Paths are under backend/app or frontend/src as appropriate.
- Updated backend app/main.py, services/database.py, schema.sql, tests/test_market_socket.py;
  frontend src/App.vue, src/style.css, components/MarketChart.vue; AGENTS.md, README.md,
  design.md, docs/database.md, architecture.md, charting.md, websockets.md, evidence-log.md,
  AI-USE.md; added docs/replay.md and four replay evidence artifacts.
- No seek or durable replay cursor; backend/browser transport loss requires explicit load
  and restart. Backend must remain available, Yahoo need not. Large selections require
  narrowing, with up to 1,000 chart openings/baseline identities. No complete trade tape,
  entitlement guarantee, calendar/gap repair or provider-candle ingestion was added.
- Final production build: Vite 7.3.7, **411ms**, 22 modules transformed; generated
  CSS 11.70kB and JS 266.37kB (before gzip). No new dependency installation was needed.
- Final recursive source comparisons exited 0 with no differences for backend app/tests
  (Python caches excluded) and frontend src/tests between workspace and verification copy.
  Owned Uvicorn/Vite verification processes were stopped; backend shutdown completed cleanly.


## 2026-11-09 — Final Part 4.1 requirements audit

### Request, inspection and scope
- User's attached final-audit instructions requested comparison against 18 Part 4.1
  requirements, fresh setup, provider-to-browser tracing, unavailable-feed tests,
  database/replay/browser checks, both suites, documentation and submission readiness.
- Inspected project instructions, source/service/router/schema/UI/chart/transport code,
  tests, scripts, dependencies, existing evidence and documentation. No Part 4.2 work.
- The full requirement/status comparison is docs/part-4.1-review.md. Volume is explicitly
  partial for real Yahoo interval data. Repository URL, submitted hash and video are
  missing; report.md remains intentionally absent. No commit was made.

### Revised approach and code
- Found a verification flaw: scripts/verify_market_socket.py counted subscription
  snapshots as provider observations, so saved history could produce a misleading
  successful-provider outcome. It also searched only the first 1,000 raw records.
- Revised the probe to separate snapshot_records, require new non-snapshot raw events,
  query the exact ID with after_id/limit=1 and expose unverified entitlement explicitly.
  Added tests/test_verification_probe.py with mocked snapshot-only and actual-event
  branches, including ID 2001. This corrects verification, not ingestion behavior.
- Historical evidence remains historical; prior captured non-snapshot rows are not
  invalidated solely because the old script could misclassify snapshots in other runs.

### Fresh setup and actual automated results
- Created /private/tmp/marketpulse-final-review from source only, excluding .git,
  .venv, node_modules, dist, caches, .env and runtime data. Workspace file reads stalled
  during copying; the copy completed before tests/startup. This is a fresh source-copy
  test, not a literal Git checkout: there is no HEAD commit in this project yet.
- Created a fresh venv with `python3 -m venv .venv`, installed
  `.venv/bin/python -m pip install -r backend/requirements.txt`, and ran `npm ci` from
  frontend/. Both installs succeeded. Python 3.13.15, Node 24.20.0, npm 11.19.0.
- `cd backend && ../.venv/bin/python -m pytest -ra`: **117 collected, 117 passed,
  0 failed, 0 skipped, 8.00s**. One existing Starlette/httpx deprecation warning.
- `cd frontend && npm test`: **24 tests, 24 passed, 0 failed, 0 skipped**, 7 files,
  770ms. `npm run build`: **passed**, Vite 7.3.7, 22 modules, 385ms.
- `pip check`: no broken requirements (with a sandbox cache-permission warning).
- Fresh npm ci succeeded but reported deprecated whatwg-encoding/glob and **4 moderate**
  transitive dev-dependency advisories. `npm audit --json` confirmed the
  js-beautify/editorconfig/glob/minimatch chain, exit 1. These advisories remain; no
  force update, zero-vulnerability claim or unrelated dependency churn was introduced.
- Defaults initialized an empty SQLite database and both documented dev servers started.
  The installed certifi CA bundle was selected for this machine; TLS was never disabled.
  HTTP health and Vite API/WebSocket proxies worked with no .env or credentials.

### New actual Yahoo-to-browser trace
- New real-provider attempt succeeded while regular clock-window status remained
  unverified. Feed provenance/status stayed delayed: realtime_entitlement_unverified.
  Actual receipt is verified; exchange real-time entitlement is not.
- Updated probe produced provider_to_sqlite_to_websocket_verified from a new raw event
  (ID 69) while keeping the initial stored snapshots in a separate evidence field.
  Capture: evidence/final-provider-pipeline.json.
- Independently monitored newly broadcast non-snapshot frames while reading the actual
  Vue DOM. Browser observation **#453 AAPL price351.43**, source
  **2026-11-09T19:09:56.000000Z**, receipt **2026-11-09T19:09:57.619056Z** matched SQLite
  and the captured WebSocket record exactly. Original payload and normalized metadata
  are retained in evidence/final-end-to-end-trace.json. Browser values are also in
  final-browser-observation.json; later ticks can appear in the screenshot because
  the actual feed continued running. No snapshot/replay was used as fresh-provider proof.
- Native chart showed new prices, evolving OHLC/revisions and provisional/complete
  candles. AAPL/NVDA symbol selection worked. Actual stream volume stayed unavailable;
  neither daily totals nor unsequenced sizes were converted to interval volume.

### Explicit simulated outage and recorded replay
- Restarted the same captured DB under a temporary external verification wrapper around
  YahooStream. A local marker caused receive/connect to raise OSError, while FastAPI and
  its market socket stayed running. Retry base/cap=2s, budget=3. This is simulated
  upstream failure, **not an actual Yahoo service outage**; no product fault endpoint added.
- Status samples: disconnected attempt1 → disconnected attempt2 → unavailable attempt3.
  See final-simulated-outage-status.json. Browser stayed Connected, backend Available,
  saved candles and raw #897 stayed visible, age increased **6s →23s** with unchanged
  observation/candle display (final-outage-browser.json and final-browser-outage.png).
- All **450 raw rows** and raw digest remained identical during failure. No fake raw
  events appeared (final-outage-integrity.json). Candle completion may legitimately
  append an elapsed-interval constructor revision, even without a new provider quote.
- Replay loaded **228 genuine saved AAPL events**, completed 228/228 at 100×, and
  Restart/Pause/Resume worked during upstream unavailability. Paused snapshot #907
  is shown in final-browser-replay.png. Stored delayed provenance stayed unchanged;
  presentation clearly read REPLAY · RECORDED.
- Intentionally restarted backend with FEED_ENABLED=false. Replay reported transport
  loss and preserved displayed data; explicit Load selection reset/reloaded the session.
  Play/Pause/Resume worked offline. Returning to Live restored saved candles and a
  connected browser/unavailable Yahoo; 5m selection showed saved-only/empty state.
- Vite logged expected ECONNREFUSED/ECONNRESET during deliberate backend restarts;
  backend/browser recovery was observed. These were intentional interruption effects,
  not omitted failures. Final browser console warn/error lookup returned [] separately.

### Database survival and deterministic replay
- Genuine captured DB contained **907 rows** after shutdown. Two repeated initializations
  preserved count and row SHA-256 exactly:
  `6ecf41c863d00057f9c21ca962eee0da6f27eff57976d4711deb689aed1e1855`.
- Integrity audit: ok, 0 foreign-key violations, 0 revision-gap groups, 0 invalid audited
  metadata rows. Two complete 228-row AAPL replay runs returned identical sequences
  and did not write records. See final-database-verification.json. Final audit CLI
  after browser verification again passed with 907 rows. No schema migration required.
- Synthetic regression suites verify identities, original metadata/UTC timestamps,
  exact duplicates/same-price distinctions, append-only multiple revisions, late
  source-time bucket changes, historical retrieval, snapshot bounds and replay controls.
  These deterministic offline tests are not presented as newly received provider data.

### Separate simulated volume capability check and browser limits
- Created a **different disposable database** with eight explicit simulated SPY candles,
  fixture metadata and known interval volume [100,250,125,400,300,150,500,200]. It never
  mixed with the genuine provider capture. The normalized schema's Yahoo-shaped source
  namespace was used for API compatibility; data_mode=simulated and fixture metadata
  explicitly establish that these are not provider observations.
- Native browser histogram displayed 8 bars with SIMULATED labels and the supplied
  values. Fit view worked. Replay showed 1 bar at 1×, then 8 bars and 8/8 complete at
  100×, retaining simulated original provenance under REPLAY · RECORDED presentation.
  Captures: final-simulated-volume-fixture.json, final-browser-simulated-volume.png,
  final-browser-volume-replay.png. This verifies renderer capability only; actual
  Yahoo interval-volume visualization remains unmet/unavailable.
- Inspected 1440×1000 desktop layout and the normal side-panel state, native charts,
  status/age/source/receipt labels, selection, empty history, feed outage, replay controls,
  transport-error/reload and mode switching. Native date-time editing was not retried
  after the preceding stage's automation timeout; range/order serialization remains
  covered by tests. No exhaustive device/accessibility claim.
- Reset viewport, closed temporary tab, and stopped all owned backend/Vite processes.
  Runtime databases/environments remain outside the repository. No credentials used.

### Files, documentation and readiness
- Code: updated backend/scripts/verify_market_socket.py; added
  backend/tests/test_verification_probe.py. No product architecture rewrite needed.
- Updated README.md, AGENTS.md, design.md, docs/architecture.md, docs/database.md,
  docs/evidence-log.md and AI-USE.md. Added docs/part-4.1-review.md and the final-* JSON/PNG
  artifacts referenced above. Future Part 4.2 extension points are design-only.
- Recursive comparisons of tested backend app/tests/scripts, frontend src/tests,
  package-lock.json and requirements.txt against workspace exited 0 with no differences
  (Python caches excluded). Tested code matches the delivered workspace.
- `git remote -v` returned no remote; `git rev-parse --verify HEAD` failed because no
  commit exists. No demonstration video was recorded/uploaded. Eventual report-only
  Canvas submission still needs those real links/hash. report.md intentionally absent.


## 2026-11-11 — Requested report creation
- User explicitly requested report.md, authorizing its creation after earlier deferral.
- Created the report from the November 9 review and retained evidence. Test counts,
  provider tracing, simulated outage/volume distinctions and limitations are attributed
  to that audit; no new test or browser execution is claimed for report authoring.
- Rechecked Git metadata: no configured remote and no HEAD commit. The report marks
  repository URL, submitted hash and demonstration-video link pending. No commit,
  video, publication or Part 4.2 work was performed.
- Supporting documentation links remain relative until a real repository URL/commit
  can provide accessible submission links. The report is clearly marked a draft.

## 2026-11-11 — Fresh streaming label refinement
- User requested Real-time unverified for fresh Yahoo streaming, preserving delayed/stale
  for older data. Inspected AGENTS, freshness logic, dashboard and existing tests first.
- Backend FeedStatus now emits real_time_unverified for fresh unconfirmed observations,
  including outside regular hours. Reason/session context is retained; confirmed fresh
  regular-window live state is unchanged. No schema/data-mode migration or row rewriting.
- Vue recognizes the new state, ages it locally into delayed/stale using source and
  receipt thresholds, and displays Real-time unverified in feed/price classification.
  Stored provenance is explicitly labeled separately in chart footer/candle details.
  Replay/simulated labels and disconnected/unavailable behavior remain distinct.
- Added backend regression for 15/16/120/121-second boundaries, independently old
  receipt, weekend context and unchanged provenance. Added frontend regression for
  fresh→delayed→stale, retained prices and disconnection without new observations.
- First frontend run: 24 passed / 1 failed. The new test advanced fake time beyond the
  socket's 10-second idle watchdog, so it correctly disconnected before delayed status.
  Corrected the fixture to send status heartbeats without refreshing source/receipt
  timestamps; this tests aging on a connected but quiet feed without disabling safeguards.
- Verification in source-matched /private/tmp/marketpulse-final-review:
  `cd backend && ../.venv/bin/python -m pytest`: **118 passed**, 2.48s, one existing
  Starlette/httpx deprecation warning. `cd frontend && npm test && npm run build`:
  **25 passed**, 7 files, 593ms; build passed (Vite 7.3.7).
- Applied source updates to running preview and restarted its backend with Yahoo enabled
  and TLS verification. Existing tab showed provider Connected, Real-time unverified,
  source age 3/8/13 seconds and outside regular trading context. Actual provider data,
  not a simulated UI fixture. Screenshot: evidence/real-time-unverified-label.png.
- Updated README/design/protocol/architecture/database documentation, report amendment
  and AI-USE. Earlier dated evidence remains historical. No commit or Part 4.2 work.

## 2026-11-11 — Live 5-minute and 15-minute support
- User requested live support for 5m/15m. Read project instructions/database identity
  documentation and inspected repository, service, completion, socket and Vue selection.
- MarketDataService now configures each symbol repository with 1m/5m/15m. Standalone
  repositories keep single-interval defaults for explicit isolated use. The production
  repository stores a raw observation once, rebuilds all affected source-time buckets
  and commits all revisions atomically. Failure in any interval rolls back everything.
- Duplicate raw delivery skips all interval writes; late quotes revise each affected
  historical bucket independently. Completion checks all intervals, and reconnect
  snapshots include each interval. Status/symbols expose live_intervals. Vue uses this
  capability to enable matching interval updates without saved-only warnings; old-server
  fallback remains. No extra Yahoo socket, schema change or full-history import.
- Added deterministic regressions: source-time 5m/15m aggregation with late observations,
  independent completion and restart deduplication; rollback on final 15m write; live
  WebSocket delivery/snapshots for all intervals with one raw record; Vue 5m/15m switching
  that ignores mismatched candle events. Existing regression baseline also passed.
- Final commands in source-matched /private/tmp/marketpulse-final-review:
  `cd backend && ../.venv/bin/python -m pytest`: **121 passed**, 2.59s, one existing
  Starlette/httpx warning. `cd frontend && npm test && npm run build`: **26 passed**,
  7 files, 725ms; production build passed, Vite 7.3.7, 426ms. No failing final tests.
- Restarted the running backend with TLS verification and Yahoo enabled. Initial AAPL
  selection was empty while awaiting its first new quote (other symbols had arrived).
  No sample prices were inserted to fill the gap. Actual AAPL source timestamp
  2026-11-11T21:35:53.000000Z then created 5m row #41675/opening21:35 and 15m row
  #41676/opening21:30. Their original rows/metadata are in evidence/live-all-intervals.json.
  The 15m bucket also includes available previously persisted quotes in its source window.
- Browser inspected actual AAPL 5m and 15m native charts, provisional flags, price values,
  honest age/feed status and absence of saved-only warnings. Screenshots:
  evidence/live-5m-candles.png and live-15m-candles.png. Left the user's tab on 5m.
  Upstream connection was active; after-hours AAPL was quiet and later aged to delayed
  (56.2s). This is interval streaming support, not a promise of constant quote updates.
- Did not wait a real 15-minute boundary in-browser: timer completion, late corrections
  and restart behavior were verified with deterministic simulated tests. Actual provider
  volume remains unavailable. Existing records stay unchanged, and old untouched buckets
  without saved 5m/15m rows are not bulk-backfilled.
- Updated backend services/market_repository.py, market_data.py, routes/market_socket.py,
  routes/market.py, .env.example; frontend src/App.vue; processing/socket/frontend tests;
  README, design, architecture/database/charting/socket docs, AGENTS, AI-USE and report
  amendment. No Part 4.2 work or commit. Existing server remains running for the user.

## 2026-11-11 — Automatic candle zoom and replay entry
- User first questioned inactive replay controls, then requested automatic zoom instead
  of repeated manual scrolling. Inspected chart renderer/component, dashboard/tests and
  instructions; confirmed installed Lightweight Charts setVisibleLogicalRange support.
- Added default Latest25 focus, 10/25/50/100 presets, Follow latest and Fit all. Recent
  focus uses actual row indices plus viewport padding, never invented candles. Following
  continues across updates/context changes; turning it off leaves manual navigation
  untouched on ordinary revisions. All-history/Fit all disables following. Shared price
  and volume panes use the same time range. Live/replay both use the reusable component.
- Added direct Open replay in the bottom Live-mode panel and explanatory copy instead
  of requiring discovery of the distant top mode selector. No replay backend rewrite.
- Regression tests cover recent-window bounds, incoming rows/revisions, disabled-follow
  viewport preservation, context/small-data reset, component forwarding, dashboard
  presets/fit-all and direct replay entry. Backend unchanged; no backend suite rerun for
  this frontend-only change (last backend result remains the prior 121-test run).
- A refinement initially used an inline `if` statement in a Vue change handler; compiler
  rejected it. That run had 2 failed suites / 18 executed tests passed. Replaced it with
  a named changeZoom handler; no failing code remains. Final source-matched temporary
  run: `cd frontend && npm test && npm run build`: **29 tests passed**, 7 files, 516ms;
  build passed, Vite7.3.7, 386ms, 22 modules. No dependency changes.
- Browser inspected actual native chart Latest10 zoom, follow checkbox and Fit all.
  New Open replay loaded a saved AAPL selection, Play at100x reached **76/76 completed**,
  snapshot#42757, final candle record#42743. This is genuine recorded-provider playback,
  not a new-live-provider claim. Screenshot: evidence/replay-working-with-zoom.png.
- Restored user's dashboard to Live/AAPL5m, Latest25, Follow latest enabled; three
  actual saved/received candles were visible without manual scrolling. Screenshot:
  evidence/automatic-candle-zoom.png. No page reload or chart error was needed after
  the corrected final build; the brief development compiler error was resolved.
- Updated frontend src/App.vue, style.css, components/MarketChart.vue,
  services/chartRenderer.js; tests/App.test.js, MarketChart.test.js, chartRenderer.test.js;
  README, design, docs/charting, report amendment, AI-USE and this log. Preserved stored
  data, provenance, replay isolation and backend functionality. No commit/Part4.2 work.

## 2026-11-11 — Requested GitHub repository and two-commit sequence
- User explicitly authorized a new repository named Marketpulse, an initial commit,
  then a report update containing the repository URL/initial commit hash, followed by
  a second commit without rewriting that recorded hash afterward.
- Created private repository https://github.com/FetrowSchool/Marketpulse using the
  authenticated GitHub CLI. The connector verified account identity; CLI was needed
  because the available connector has no repository-creation action.
- Reviewed 103 candidate files (~2.8MB): no ignored runtime/secret files or recognized
  credential patterns detected; all files were readable after a transient file-read
  cancellation on the first scan. SQLite databases, dependencies and virtual environments
  remain ignored. No new code changes or test reruns were needed for publication.
- The intended second commit changes report.md only, recording the first commit as the
  submitted implementation reference. The report is intentionally not updated again
  to point at the second commit. GitHub history supplies the final publication evidence.

## 2026-11-12 — Part 4.2 SMA indicators and crossover signals

### Request, branch and design
- User authorized Part4.2 indicators/crossovers only and requested a new Part2 branch.
  Created/published `codex/part-2` from main (spaces normalized and standard codex prefix).
  Implementation changes remain uncommitted; no main changes, trading or backtests added.
- Inspected instructions, schema/identity docs, persistence/history/socket services,
  frontend revision book, replay, chart lifecycle and viewport/tests before modification.
- Backend indicator service calculates20/50 completed-close averages with Decimal, resolves
  latest identity revisions/canonical openings and sorts source time. Source/type/mode
  transitions reset windows. No values for incomplete candles and no provisional signals.
- BUY previousfast<=slow/currentfast>slow; SELL previousfast>=slow/currentfast<slow;
  current equality HOLD. At least51 completed candles allow a crossing. Remaining on one
  side emits HOLD. Stable per-candle signal IDs and full snapshot replacement prevent
  duplicates; corrections can change/retract a marker while original observations survive.
- Added GET config/SMA/signals plus POST evaluate for arrived chart snapshots. Read-only
  GETs use max-ID/as-of boundaries; replay POST never reads future SQLite revisions.
  Same local CORS origins retained, with POST enabled for this concrete evaluation API.
- Vue coalesces requests, ignores stale results, clears obsolete overlays and displays
  errors independently. SMA20 blue/SMA50 gold LineSeries and confirmed arrows share the
  price pane; visibility toggle, legend and latest completed status added. Existing volume,
  attribution, selection/zoom and replay remain in the same component architecture.

### Reference and tests
- Manual closes1..50: last20=31..50 =>40.5; last50 sum1275 =>25.5. First50th candle
  cannot cross without the previous slow SMA. Independent Fraction reference verifies
  every available value for closes1..80 rather than duplicating Decimal calculations.
- Fifty100s followed by120 => SMA20=101, SMA50=100.4, BUY; followed instead by80 =>99,
  99.6, SELL. Repeated same-side closes produce HOLD. Tests cover equality, insufficient
  history, opposite crossing, incomplete completion, revisions/retractions, duplicates,
  reverse arrival, mode/symbol/interval isolation, as-of queries and read-only replay.
- Added frontend request selection/error/replay-context regression, completion/status/
  visibility tests, and line/marker replacement tests including retained price/volume
  chart operations. Installed Lightweight Charts typings confirmed supported API use.
- First backend run:129 passed/1 failed. Fixture incorrectly passed revision into the
  persistence API (which allocates revisions); removed that fixture argument. No production
  revision allocation change or overwrite workaround was used.
- Temporary verification copy lacked package.json, pytest.ini and index.html when this
  stage began. First npm attempt failed ENOENT; after manifest restoration31 frontend tests
  passed but build failed missing index.html. Restored documented source files and reran.
  No dependency upgrade/install was needed; these were temporary-copy setup failures.
- Final source-matched /private/tmp/marketpulse-final-review commands:
  `cd backend && ../.venv/bin/python -m pytest`: **132 passed,0 failed,0 skipped**,2.84s,
  one existing Starlette/httpx deprecation warning.
  `cd frontend && npm test && npm run build`: **33 passed,0 failed,0 skipped**,8 files,
  820ms; production build passed, Vite7.3.7,23 modules,440ms.

### Saved-data API and browser evidence
- Restarted existing backend against its preserved capture DB with TLS verification.
  GET /api/indicators/sma returned actual saved Yahoo candle history and crossings.
  No new live-provider pipeline verification is claimed for this stage.
- Independent read-only Fraction check of the last20/50 completed stored closes matched
  API SMA20=355.6211 and SMA50=355.63564,248 completed candles,5 unique signal IDs,
  snapshotmax69460. Original source/receipt/identity/revision and result are retained in
  evidence/part2-indicator-verification.json. This is genuine saved-provider evidence,
  not a synthetic fixture or a new live signal execution.
- Browser automation failed with native connection unavailable on existing-tab access.
  Reset and new-tab retry failed identically. No native visual/marker/volume/replay browser
  verification or new screenshot is claimed. API, Vue component, adapter tests and build
  passed; visual inspection remains outstanding until browser automation reconnects.

### Files and limitations
- New backend app/services/indicators.py, app/routes/indicators.py, tests/test_indicators.py;
  new frontend src/services/indicators.js and tests/indicators.test.js; new docs/indicators.md
  and saved-data verification JSON. Updated app/main.py, Vue App/MarketChart/chartRenderer,
  CSS and related frontend tests; README, AGENTS, design, architecture/database docs,
  AI-USE and this log. Existing report.md was not rewritten.
- No schema migration, persisted signal ledger, trades, positions, backtest engine or
  Part4.3 module. Derived signals are analytical views, not recommendations. Windows
  are limited to1000 retained candles, with fresh warm-up on that window/provenance run;
  rapid replay may briefly wait for a current coalesced API response. Existing source
  quality/volume/calendar limits remain. Exactly-once execution would need a future
  separate durable ledger; marker identity is not a trade ledger.

## 2026-11-12 — Manual simulated account, orders, fills and accounting

### Request, scope and implementation
- User authorized a persistent$10,000 SIMULATED account and manual orders/accounting only.
  Inspected existing instructions, schema/init service, routes, indicator work, Vue dashboard
  and tests. Preserved all earlier uncommitted work on codex/part-2; report.md unchanged.
- Added app/paper_schema.sql as a transactional additive component schema with its own
  accounting_schema_version1. Original schema_version1 and append-only market rows remain
  intact. Seed account insertion is OR IGNORE, never a reset/top-up. Tables cover account,
  pending/filled/rejected/canceled orders, unique immutable fills and current positions.
- services/paper_account.py owns manual reference-price execution, idempotency and exact
  accounting; routes/paper.py adds account/position/order/fill/trade GETs and explicit
  submission/execute/cancel POSTs. No brokerage, signal subscription, automatic trade or
  backtest. Optional signal reference is metadata, not an execution trigger.
- Long-only whole shares, no leverage/shorts, fees0/slippage0. Pending orders reserve
  nothing, retain their creation reference price and revalidate funds/shares on manual Fill.
  Invalid request422 creates no order; insufficient cash/shares persists rejected with
  no fill/account change. Terminal order transitions/details and fill records are protected.
- All money is integer micro-USD. Buy cost adds to remaining basis; partial sales allocate
  exact rational basis with half-even unit rounding; full close releases all residual.
  Average price is display-only, never used for cost release. Realized P/L is not added
  to cash twice. Saved source marks produce unrealized/equity; missing marks stay null.
- client_order_id/request hash is unique; identical retries return original order and
  filled execute retries return the original fill. Conflicting keys409. BEGIN IMMEDIATE
  serializes balance validation and writes; unique order fill guards double execution.
- PaperAccount.vue adds balances, manual price/quantity/side form, pending Fill/Cancel,
  positions with mark age/provenance, and order/fill histories below the usable chart.
  Lost-response retries reuse their client identity. Replay disables submit/fill; account
  is neither replayed nor reset. Account failures leave the market/chart subsystem usable.

### Known references and actual automated results
- Independent numerical example: buy10x100 and10x120 =>20 shares/basis2200/avg110/cash7800.
  Mark130 =>equity10400/unrealized400. Sell5x140 =>cash8500/realized150/basis1650; remaining
 15x130 =>unrealized300/equity10450=10000+150+300. Close15x90 =>cash/equity9850,
  cumulative realized−150, unrealized0. Test assertions match these manual figures.
- Precision example: buy1x0.100001+2x0.100000, sell individually at0.200000 =>basis
  released0.300001, realized0.299999, cash10000.299999. Exact half-even ties and large
  integer allocation tested independently of displayed rounded averages.
- Added tests for initial/unpriced account, buys/sells/partial/final close, quantities,
  invalid symbols/sides/prices, fees/slippage, retained rejections, pending/cancel,
  duplicate/conflicting/concurrent requests, competing buys without overspend, rollback
  on injected fill failure, restart/initialization, market-row preservation, API errors,
  missing valuation, Vue manual actions/replay guard and lost-response idempotency.
- First full run passed157 backend/36 frontend and build. Added exact-allocation/quote
  rounding and distinct-buy concurrency tests; final verification in source-matched
  /private/tmp/marketpulse-final-review:
  `cd backend && ../.venv/bin/python -m pytest`: **159 passed,0 failed,0 skipped**,4.11s;
  one existing Starlette/httpx deprecation warning.
  `cd frontend && npm test && npm run build`: **36 passed,0 failed,0 skipped**,9 files,
  1.70s; Vite7.3.7 build passed,24 modules,834ms. No new package/dependency installed.
- All executed test trades used temporary test DBs; none were executed in the user account.

### Actual migration/API evidence and browser limitations
- Gracefully stopped the prior backend, created a SQLite-aware backup outside the repo,
  and hashed every saved observation before two initializations. All **85,607 rows**
  retained ordered-row SHA-256
  `d5d4077662b47c734127b70773015b03f7553123841c1dd758f86b59135dad0d`.
  Integrity/FK/revision audits passed. See evidence/paper-account-migration.json, including
  serialization details. Existing market rows and revisions were not updated or dropped.
- Restarted the actual backend with the additive schema. GET /api/paper/account returned
  modeSIMULATED, starting/cash/equity10000.000000, realized/unrealized0, no positions,
  no orders/fills. This verifies startup/account initialization; not a real trade claim.
- CUA inventory worked for native apps but reported no browser connection/native pipe.
  A native Safari fallback timed out/reset its kernel. No successful visual account,
  order-form or new screenshot is claimed. API/component/renderer regression tests and
  build passed; visual browser verification remains outstanding.
- The native fallback caused a long tool timeout; after it returned, continued with
  documentation and final checks. No user-account order was submitted during that attempt.

### Files and remaining limits
- New backend app/paper_schema.sql, services/paper_account.py, routes/paper.py and
  tests/test_paper_account.py. Updated services/database.py and app/main.py.
- New frontend components/PaperAccount.vue and tests/PaperAccount.test.js; updated
  App.vue/style.css. Updated README, AGENTS, design, architecture/database/indicator docs,
  AI-USE and this log. Added docs/paper-trading.md and migration JSON evidence.
- Single local USD account, no auth/multiple accounts, no reset/deposits/withdrawals;
  history UI latest100/API max1000 per response. Manual prices may differ from markets;
  no liquidity/spread/partial-fill model. Quotes can be stale; unpriced equity is unknown.
  Micro-unit rounding is documented; average display rounding does not drive accounting.
  No automatic trading, backtest, real brokerage or new report/commit was added.

## 2026-11-12 — Confirmed SMA crossover → automatic SIMULATED account
Prompt: connect completed-candle SMA20/50 crossings to opt-in simulated execution,
20% whole-share BUY/full managed SELL, subsequent-price timing, persistent idempotency,
replay isolation, controls, audit trail and tests; no backtesting.

Files: strategy_schema.sql; services/strategy.py; routes/strategy.py; database.py;
paper_schema.sql; paper_account.py; main.py; StrategyPanel.vue; App.vue; MarketChart.vue;
chartRenderer.js; PaperAccount.vue; style.css; test_strategy.py; StrategyPanel.test.js;
chartRenderer/MarketChart tests; README/design/architecture/database/strategy/paper-trading/
indicators/AGENTS/AI-USE documentation and this evidence log. Earlier indicator/manual
account changes also remain uncommitted on codex/part-2. report.md was not modified.

Decisions: first latched signal per scope/candle, no historical catchup on enable,
next eligible observed source/receipt time after confirmation, pooled average cost with
separate strategy share ownership, one transaction for execution/account/decision.
Recorded replay never invokes engine. Disable cancels pending decisions but retains
shares; explicitly enabled configuration persists restart. Historical next-open helper
is timing policy only, not a historical execution runner.

Failure/fix: initial frontend run38passed/1failed exposed that chart's reactive watcher
forwarded only two marker arguments; fixed to forward strategy fills on updates as well
as initialization. Final expanded suite: `cd backend && ../.venv/bin/python -m pytest`
**173passed** (6.32s; existing Starlette/httpx deprecation); `cd frontend && npm test &&
npm run build` **39passed/10files**, successful Vite7.3.7 production build (25modules).
All strategy prices/examples are deterministic fixtures, not provider/live evidence.

Migration: SQLite-aware backup to /private/tmp/marketpulse-before-strategy.sqlite3,
two initializations, before/after row hashes identical for89,807 observations and all
account/order/fill/position rows. Integrity ok, no FK violations/revision gaps. Exact
JSON: evidence/strategy-migration.json. Legacy nonempty fill migration separately tested.
Running backend restarted successfully; auto remainsOFF and no user-account test orders
were placed. No new live automatic fill is claimed.

Browser: CUA inventory failed with `native pipe path unavailable: No such file or directory`.
No successful visual workflow/screenshot is claimed. Frontend controls, isolation and
fill-vs-signal markers were verified by automated tests. Remaining limits: one active
scope, no offline catchup/historical runner, no exchange liquidity model, no per-strategy
P/L, browser visual review still outstanding. These tests establish behavior, not returns.


Final read-only runtime check: GET /api/strategy/status returned SIMULATED, enabled=false,
state=disabled, SMA20/50 allocation20%, no signals/decisions/actions, cash/equity$10,000
and no positions.17 implementation/test files matched the tested temporary copy byte for
byte. The first local curl was blocked in the sandbox; the authorized host-local retry
succeeded. Documentation script initially used unavailable `python`, then completed with
`python3`; these tooling failures did not change application behavior.

## 2026-11-12 — Isolated historical SMA backtesting
Prompt: event-driven stored-candle backtesting, shared crossover rules, configurable
balance/periods/range, next-open20% whole-share execution, isolated persisted results,
metrics/equity/trade UI, deterministic verification and bias documentation.

Inspected AGENTS.md, observation/schema docs, indicator calculator, automatic strategy,
paper accounting, app factory/routes and Vue dashboard/tests before modifying. Files:
backtest_schema.sql; services/backtests.py; routes/backtests.py; tests/test_backtests.py;
indicators.py (shared sma_step); paper_account.py (shared allocation_quantity); strategy.py
(shared sizing call); database.py/main.py wiring; BacktestPanel.vue/test; App.vue/style.css;
README/design/AGENTS/AI-USE; architecture/database/strategy/backtesting docs; this log and
evidence/backtest-verification.json. Earlier Part4.2 work remains uncommitted; report.md
was not changed. No dependency installation or Yahoo downloader was introduced.

Decisions: first completed receipt/ID per opening; exclude later revisions, never final
corrected-history lookahead. Completion availability=max(interval end,receipt). Late older
completions cannot rewrite past decisions/marks. Shared SMA equality rules and exact20%
sizing; opening-only fills after signal availability. No warm-up before range. Zero
commission/slippage and no forced liquidation. Completed trades mean closed round trips,
not fills. No account/strategy call or live broadcast from the backtest engine.

Verification environment: matching source copy /private/tmp/marketpulse-final-review
with its installed Python3.13.15/Vite7.3.7 dependencies, because workspace dependency reads
have previously stalled. First full run190backend/42frontend passed; added provider-origin
and retrospective-availability tests, then final backend suite **192passed**,1existing
Starlette/httpx deprecation warning (4.37s). Frontend `npm test && npm run build`:
**42passed/11files**, production build passed,26modules (1.07s). No test failures occurred
in this stage. Tests use explicitly simulated fixtures; no provider connection dependency.
Known fast2/slow3 example independently verifies133shares at15→9, loss798,
ending equity9202, return−7.98%, drawdown9.31%; default20/50 matches existing indicators.

Saved-data verification: SQLite-aware backup /private/tmp/marketpulse-before-backtests.sqlite3,
two initializations, two identical runs excluding run ID,292 first-completed AAPL1m
candles. Original108,941 observations and all account/strategy rows remained byte-equivalent
by ordered-row hashes; automaticOFF; no main account orders/fills created. Integrity ok,
foreign-key/revision audits pass. Exact metrics/fingerprint/row hashes are recorded in
evidence/backtest-verification.json. These are saved-provider-derived observations, not
a new live-feed probe and not evidence of future profitability. New results only are
persisted in backtest_runs. Backend restarted successfully on127.0.0.1:8000.

Browser inventory was attempted through CUA and failed: native pipe path unavailable.
No new screenshot/visual workflow verification is claimed. Frontend behavior is covered
by tests. Remaining limits include incomplete local history, conservative receipt timing,
no Yahoo historical downloader, market-calendar/corporate-action coverage, simplified
liquidity/slippage, survivorship bias and parameter overfitting; details in backtesting.md.


Final runtime check: GET /api/backtests/1 restored the saved292-candle BACKTEST result;
GET /api/strategy/status confirmed enabled=false and live account cash$10,000. Fourteen
changed implementation/test files match the tested runtime copy byte-for-byte. Frontend
was rerun after clarifying the live panel's separate-backtest label and making SVG x
coordinates proportional to UTC elapsed time;42 tests and build passed again.

## 2026-11-12 — Part4.2 verification and CI
Prompt: independently verify batch/incremental SMA20/50, full strategy/accounting/backtest
paths, browser UI, push/PR GitHub Actions, and document actual outcomes; no Part4.3.
Inspected AGENTS.md, existing test files, requirements/lock manifests, app config and
indicator/strategy/account/backtest components before making changes.

Changed/new files: .github/workflows/ci.yml; backend/scripts/verify_references.py;
backend/tests/test_reference_verification.py; test_strategy.py; test_paper_account.py;
test_backtests.py; docs/verification.md; evidence/sma-reference-verification.json;
README/AGENTS/design/architecture/indicators/AI-USE documentation and this log. Production
behavior/schema, report.md and user persistent account were not modified.

Reference: six synthetic60-close datasets; exact Fraction batch and rolling sums plus
pandas3.1.1 rolling means compared with app batch/incremental helper. Expected boundary
values are in verification.md and measured JSON, including rising1..50 SMA20=40.5,
SMA50=25.5;50constant100 then120→101/100.4 BUY; next80→100/100 HOLD; next80→99/99.6 SELL.
Tolerance absolute1e-9 USD, relative0; observed max2.3283064365386963e-10 (bound-price
fixture), zero for the other five datasets. Insufficient/window/missing/incomplete/
revision behavior is tested separately. No reference values were invented as test results.

Full-path trace tests assert confirming candle FK, SMA values, signal ID, decision,
order/fill IDs, execution quote link and16-share/cash8000 outcome. A second hand table
checks3@99.80+7@102.10 cost1014.10, partial4@104.20 realized11.16, cash9402.70,
remaining6 marked103 unrealized9.54/equity10020.70; rejections preserve state/fees0.
Entire14-event backtest curve is checked against10000×9,9069×3,9202×2 with
next-bar IDs4→5/6→7 and drawdown9.31%. Existing replay/restart/duplicate tests remain.

Actual commands in /private/tmp/marketpulse-final-review (matching source; existing
installed dependencies): `cd backend && ../.venv/bin/python -m pytest`: **204passed**,
6.30s,1existing Starlette/httpx deprecation. `../.venv/bin/python scripts/verify_references.py
--output <workspace>/docs/evidence/sma-reference-verification.json`: passed and saved
measured expected/actual/error values. `cd frontend && npm test && npm run build`:
**42passed/11files**,1.27s; Vite7.3.7 build succeeded,26modules/618ms. `python -m pip check`:
no broken requirements (sandbox pip cache warning only). No live Yahoo dependency.

CI: official checkout/setup-python/setup-node documentation inspected; workflow usesv7,
Ubuntu24.04/Python3.13/Node24, locked installs, Yahoo disabled, push/PR/manual triggers,
read-only contents permission, cache paths and15-minute timeout. Local Ruby YAML parse
and event/feed assertions passed. Initial ad-hoc validator wrongly expected10 steps;
corrected to validate actual9-step workflow semantics. No pytest/Vitest failures occurred.
An old pandas documentation URL returned404; current official typing.Rolling.mean path
was found. No GitHub-hosted execution/green check is claimed; files remain uncommitted.

Browser: CUA listBrowsers attempted; native pipe path unavailable. No page rendered or
manual UI orders executed and no screenshot/visual verification claimed. Browser checklist
for overlays/markers/toggles/account/manual/auto/history/backtest/equity/replay/feed remains
explicitly blocked in verification.md; automated jsdom/API coverage is separate. No user
account trade, feed restart, commit/push, dependency update or Part4.3 changes were made.


Source-copy audit initially found legacy backend/scripts/verify_database.py absent from the temporary tree (no content differences elsewhere). Restored this unchanged, unrelated standalone script; final comparison: 74 app/test/script/frontend files match byte-for-byte. This audit assertion was separate from passing pytest/Vitest runs. Compact actual-results summary: evidence/part2-verification-summary.json.

## 2026-11-12 — Final Part4.2 requirements audit
Prompt: inspect all22requirements; trace observations→completed candles→SMAs→signals→
decisions→orders→fills→account, representative backtest, exact tests/build/CI/browser and
simulation/security checks; update docs, no report creation/commit/Part4.3.

Inspected conventions, tracked source/manifests, services/routes/frontend chart/panels,
existing tests/reference/architecture/schema docs and local workflow. Corrected stale
“no trading/backtest” prose in architecture/design/indicators/paper-account docs and the
strategy timing-helper docstring. No behavioral code/schema change was necessary.
New review: docs/part-4.2-review.md; evidence/part42-final-trade-trace.json,
part42-final-backtest.json, part42-final-audit.json. Updated README/AGENTS/design,
architecture/verification/indicators/paper-trading/AI-USE docs and this log. Existing
report.md unchanged (SHA25697718b1ce455461c2610d5427183aaa2f266149cbff538fe0070138f992f6a74).

Executed real app callbacks in a new temporary fixture DB:50completed100closes;
source120 at15:50:30 received15:50:31 stays incomplete/no order; completion at15:51:00.500
confirms SMA101/100.4 BUY and waits with no order. Source125 at15:51:01 received15:51:02
executes16shares, cost2000, cash8000, equity10000, realized/unrealized0, fees0. Confirming
candle/inputs/signal/decision/quote/order/fill IDs and original payloads saved in trace.
Duplicate quote leaves one fill. Explicit synthetic fixtures, not live-provider evidence.

Saved-data run used a SQLite backup in another disposable DB: AAPL1m,Nov9–13exclusive,
SMA20/50,10000initial;327first-completed candles,12crossings,11fills,5round trips,
652equity events; cash8216.324500/5open shares, equity9996.525000, realized−5.100500,
unrealized+1.625500, return−0.0347500%, win rate20%, maximum drawdown0.1657518944…%.
Two runs matched excluding ID; all11 market/account/strategy tables in backup retained
same hashes. User's actual database/account never received audit orders/backtest writes.
Exact result/histories/quality: part42-final-backtest.json. Not a profitability claim.

Actual checks in matching /private/tmp/marketpulse-final-review:
- First full pytest204passed/1existing Starlette-httpx warning,6.57s; after docstring
  correction rerun204passed/1warning,5.19s.
- Reference probe rerun passed; measured output identical to saved360point evidence.
- npm test42passed/11files,1.30s; npm run build passed,26modules/573ms.
- Local Ruby YAML parse, push/PR events, disabled feed and working-directory checks pass.
- Read-only local HTTP: healthok/databaseconnected/version0.1.0, Vite HTML received,
  feedreal_time_unverified, automaticOFF, user accountcash10000. No browser proof inferred.

GitHub connector initially rejected wrong repository argument name, then corrected
read-only request returned workflow_runs=[] for HEAD90cb7a00a7c9f56125fb1fd35b9140edf2a7511b.
Workflow is still local/untracked, no hosted pass claimed. Branchcodex/part-2; no commits
or pushes. Browser inventory again failed with native pipe path unavailable. All Part4.2
visual checks remain blocked, and old Part4.1 images were not repurposed as evidence.

Security:103tracked files, no tracked .env/databases/dependency dirs; scoped common
credential/private-key patterns in tracked text plus current app/workflow found0paths.
All-local-ref filename history check for *.sqlite*,*.db,.env returned0matches (slow but
completed). Not a full historical secret-content scanner. No broker SDK/routing found;
incomplete/replay/duplicate/isolation/account tests pass. Part4.3 not begun.

Outstanding: actual Part4.2 browser workflow, explicit commit/push and hosted CI check,
submitted Part4.2 hash, accessible30–60second Part4.2 video, and later requested report.
No false completion claim is made. Current scope/status matrix and file list are in the
review; earlier actual marker-forwarding/validator/source-copy failures remain recorded.


## 2026-11-12 — Chart-side simulated account / manual trading layout
Prompt: make the simulated account easier to see and trade while watching candles.
Inspected AGENTS.md, App.vue layout, PaperAccount.vue state/order handling, chart sizing,
CSS breakpoints and existing frontend tests before changing presentation.

Files: frontend/src/App.vue; components/PaperAccount.vue; style.css;
frontend/tests/PaperAccount.test.js; README/design/architecture/AI-USE docs and this log.
Desktop chart left, sticky340–360px account/ticket right; one component/state/GET refresh
cycle and idempotent manual form. Account balance/P&L, selected-symbol ownership, current
displayed reference+feed/time and indicative cost/proceeds visible in rail. Full-width
positions/orders/fills next row. Market metadata expandable; replay/strategy/backtest
remain below. <=820px stacks chart/ticket/ledger with no sticky inner scrolling. Existing
manual pricing, pending orders, replay restrictions and backend accounting are unchanged.

Tests: initial42frontend passed/build; added meaningful selected-symbol/price-reset/
reference-estimate/no-automatic-POST/replay regression, final **43passed/11files** (938ms),
Vite7.3.7 build passed/26modules (436ms). Tested in matching dependency-equipped temporary
copy, synchronized to running Vite. No failed test or invented visual result. Backend
suite also rerun; final result recorded below.

CUA attempted running app tab via getTab; native pipe path unavailable. No successful
browser inspection or screenshot is claimed; desktop/mobile visual QA remains pending.
No new dependency, broker/real money, strategy enable action, account reset, report rewrite,
commit or user-account test trade was performed. This is a presentation change only.


Final backend regression: `cd backend && ../.venv/bin/python -m pytest` **204passed**,
4.64s, one existing Starlette/httpx deprecation warning. Four modified frontend source/test
files matched the tested/running temporary copy byte-for-byte. Browser verification remains
blocked; no claim about observed pixel/layout quality is made.

## 2026-11-12 — Hide/Show controls across dashboard windows
Prompt: extend market-information/candle-details collapse behavior to all windows.
Files: frontend/src/components/CollapsiblePanel.vue; App.vue; PaperAccount.vue;
StrategyPanel.vue; BacktestPanel.vue; style.css; tests/CollapsiblePanel.test.js;
tests/PaperAccount.test.js; README/design/architecture/AI-USE docs and this log.

Shared native details/summary wraps the chart, four status cards, simulated account and
activity ledger, observations, replay, automatic strategy and backtest. Main panels
initially open; existing market details stays closed. Inner position/order/fill tables
also have disclosure headers. Slot content remains mounted. Status/refresh/streams keep
running, no strategy order or replay command occurs on toggle; strategy ON/OFF remains
visible in collapsed summary. Collapsed state is local, not persisted across reloads.

First frontend run44passed/1failed: test used a static input value=empty-string slot,
which Vue correctly reapplied on slot rerender. Revised the fixture to use a real parent
v-model draft, matching application form ownership; also exercised the real paper ticket
collapse→account refresh→reopen retaining quantity/reference price and no automatic POST.
Final `npm test && npm run build`:45passed/12files (983ms), successful Vite7.3.7 build,
27modules/439ms. Backend pytest204passed/1existing Starlette-httpx warning,5.71s.
Checks ran in matching /private/tmp/marketpulse-final-review using existing dependencies.

CUA getTab on the running local app failed: native pipe path unavailable. No rendered
browser inspection/screenshot is claimed. No backend behavior/dependency, live account
trade, strategy enable action, report rewrite, commit or Part4.3 work was introduced.


## 2026-11-12 — Remember hidden windows and shrink collapsed status cards
Prompt: preserve hidden-window choices on refresh; top four cards currently hide text
but retain their square height. Inspected CollapsiblePanel, all panel usages/native
details, status-grid CSS and disclosure tests.

Files: frontend/src/services/panelPreferences.js; components/CollapsiblePanel.vue;
App.vue; PaperAccount.vue; StrategyPanel.vue; BacktestPanel.vue; style.css;
tests/CollapsiblePanel.test.js; tests/panelPreferences.test.js; README/design/architecture/
AI-USE documentation and this log. Stable versioned browser-local keys cover all main
panels plus native market details, account assumptions/position/order/fill sections and
backtest histories. Only open/closed preferences are stored. Header titles/symbol/mode
changes do not change identity. Blocked/full/malformed storage falls back safely.

CSS fix: status-grid align-items:start and closed status-card auto-height/min-height0
prevent grid stretching; cards shrink to header bars so controls remain available.
Tests verify close→unmount→remount restores state, opening saves again, changed titles
retain identity, independent native disclosures restore, and storage failures do not throw.
Actual results in matching /private/tmp/marketpulse-final-review: backend204passed,
1existing Starlette/httpx deprecation,5.44s; frontend48passed/13files,1.19s;
Vite7.3.7 production build passed/28modules,468ms. No test failures in this stage.

CUA attempted getTab for local app; native pipe path unavailable. No browser screenshot
or rendered sizing verification is claimed. No backend behavior, account/order/strategy
setting, dependency, report, commit or Part4.3 changes. Same-origin browser storage is
required; clearing site data removes layout preferences.


## 2026-11-12 — Move market selectors into the chart panel
User requested Live/Replay, stock company and1/5/15-minute controls on the market panel itself. Moved the existing three bound selectors from topbar to a chart-local toolbar in frontend/src/App.vue; added responsive market-selector CSS in style.css. Existing switch handlers and selection behavior are unchanged. Updated README/design/architecture and this log. Running Vite source synchronized. Backend204passed/1existing warning (6.49s); frontend48passed/13files (1.44s); production build passed/28modules (555ms), using matching temporary runtime. No test failures, new tests/dependencies, backend/account changes, report/commit or Part4.3 changes. Browser visual verification remains unavailable and was not newly claimed.

## 2026-11-12 — In-app Yahoo feed reconnect/recovery
Prompt: reactivate Yahoo from the app rather than requiring agent intervention.
Inspected MarketDataService start/stop/run/completion, repository transactions, market
API, chart selectors and existing lifecycle/UI tests. Files: services/market_data.py;
routes/market.py; backend/tests/test_feed_reconnect.py; App.vue; style.css;
frontend/tests/App.test.js; README/design/architecture/AI-USE and this log;
evidence/feed-reconnect-verification.json.

Added explicit serialized stop/probe/reset/start recovery, runtime enable for a disabled
feed,3second repeated-request coalescing and idempotent start guard. Preserves source/
receipt/dedup/repositories and user account/strategy settings. POST /api/market/reconnect
returns202 request status,503 storage error or403 untrusted Origin. UI button beside
market selectors shows pending/error/connection-requested, disabled in replay; no fake
live status or quote. Automatic bounded provider retries remain unchanged.

Deterministic tests: disabled-feed enable, concurrent clients→one stream, old close before
new connection, task count, DB failure/recovery, safe API errors/origin rejection, account
and strategy isolation, explicit frontend POST/error/replay behavior. Actual full results
in /private/tmp/marketpulse-final-review: backend208passed/1existing warning,5.85s;
frontend49passed/13files,1.31s; Vite7.3.7 build passed/28modules,520ms. No failures.

Running old backend had stopped with database_error again; underlying original storage
failure cause is not established by this feature. Restarted it to load endpoint, then
actual same-origin POST returned202/connecting. Follow-up showed Yahoo connected,
successful_connections2, accepted_observations29 (up from18), a newer AAPL source timestamp,
real_time_unverified/outside_regular_hours and persistence no_failure_reported. Exact
statuses in feed-reconnect-verification.json. User automatic strategy was ON before and
after; cash10000 remained unchanged at the control check. Did not disable/enable trading
or submit test orders. Genuine subsequent strategy behavior remains user-configured.

CUA getTab failed with native pipe unavailable. API/provider recovery was verified, but
no successful browser click/layout inspection is claimed. Settings enable is process-only;
control cannot start a backend process that is down or repair persistent storage failures.
No report rewrite, commit, dependency change, brokerage or Part4.3 implementation.


## November16,2026 — Requested test rerun and documentation; no commit/push
Prompt: “run the test to make documentation ... once report.md is finished [user] will
give the prompt to push.” Ran checks/documentation only; report.md unchanged, no application
source edits and no GitHub mutation. Main account was not used for test orders.

Environment: exact source copy /private/tmp/marketpulse-verification-20261116, existing
November16 locked Python/Node dependencies. Captured87source/test/config/manifest hashes;
all stayed unchanged. Backend pytest208passed/0failed/1existing Starlette/httpx warning,
4.98s pytest-reported; frontend49passed/13files,1.40s; Vite7.3.7 build passed/28modules,
453ms. Independent SMA script passed360synthetic points, max absolute error
2.3283064365386963e-10 USD within1e-9 (relative0). Full command metadata/logs/JUnit/reference
JSON are in docs/evidence/2026-11-16, with workstation usernames/hostnames redacted.

Browser access worked for a new explicitly labeled fixture app on5174/backend8001, with
its own temporary DB and provider intentionally offline.17checks passed: chart/volume/
SMAs/markers/toggle, manual BUY/SELL/rejection, full automatic crossover→observed-price→
fill/account path, nonzero unrealized P/L, backtest curve/history/error, replay pause/
resume/completion and disabled trading, returnLive, compact cards and reload persistence.
Actual screenshots/AX texts/check JSON are archived. This is synthetic fixture evidence,
not fresh Yahoo/real market volume. Test-only harness endpoints existed only in the
external temporary module; no production routes were added.

Known arithmetic: manual10@100→10@110 yields cash10100/realized100. Automatic BUY16@125
and SELL16@90 leaves cash9540/realized−460. Backtest is isolated: initial10000→9440,
−5.6%,1roundtrip/2fills, maximum event-mark drawdown7.2%; repeat UI run matched payload
except ID. Replay30/30events and backtest left the separate paper ledger5orders/4fills/
cash9540unchanged at that checkpoint. Additional explicit manual MSFT1@80 then1@90
verified unrealized10/equity9550 and final cash9550/realized−450. No production-account
orders were placed. Collapsed card95→43px and stored closed state survived reload.

Actual revised approaches: expected rejection initially said “insufficient manual shares”;
empty-position app correctly returned “insufficient shares.” Updated the driver assertion.
Datetime-local replay range fill failed in the automation path; retained generated15minute
range and100×speed, verified playback completion. Manual replay-date editing is not claimed.
A button-role locator missed native summary; used observed summary element. These were
driver revisions, not hidden application failures; no application patch was made.

CI YAML/events/working-directory/feed-disabled checks passed locally. Workflow remains
uncommitted; no hosted CI execution or green check was claimed. New docs:
docs/testing-2026-11-16.md, browser-test-cases.md, evidence/2026-11-16/* (redacted logs,
source hashes, JSON, actual screenshots and reproducible fixture harness/config).
Updated README, AGENTS, design, architecture, verification, Part4.2 review, AI-USE and
this log. Source changed0files; no dependency upgrades, report rewrite, commit/push or
Part4.3 work. Remaining: hosted CI after authorized push, submitted commit/video/report,
no new live-provider browser validation and the existing execution/data limitations.


## November 18, 2026 — confirmed chart signal presentation

User requested BUY/SELL crossover arrows, independent visibility, details and actual backtest
signals without changing trading logic. Existing marker support was extended, not rebuilt.
Read-only saved-chart endpoint and fill association metadata added; no schema/trading changes.
Final isolated verification:212 backend tests passed (one existing deprecation warning),
58 frontend tests passed/14files; production build passed. Source hashes compared to workspace.
Actual CUA fixture browser verification confirmed arrows/fills/SMA/volume and details, controls,
symbol isolation, unavailable feed and separate saved backtest context. Found/fixed/rechecked
volume-label overlap. Setup copy race caused one temporary build failure; final run passed.
Fixture servers first failed to bind under sandbox; authorized local-listener escalation worked.
No new live-provider or hosted-CI success claimed. No main-account test trades, report edit,
commit/push or Part4.3. [Detailed results and files](chart-signals.md),
[actual screenshot](evidence/2026-11-18-markers/backtest-markers.jpg).


## November 29, 2026 — Part 4.3 explicit AI decision API

Prompt: add configurable OpenRouter recommendations from actual workstation context, strict
validation, persistent attempts and a frontend panel; no AI execution/chat/vision/audio.
Created codex/experimental from main9d1d3d3. Reviewed repository instructions, market,
indicator, strategy, accounting, backtest and frontend architecture. Added ai_decisions.py,
routes/ai.py, ai_schema.sql, configuration/factory/initializer wiring, AIDecisionPanel and
mocked tests. Updated README/AGENTS/design/architecture/database/AI-USE and AI contract.
No report change, commit or push.

Final source matched83 app/test files between workspace and isolated source copy
/private/tmp/marketpulse-ai-20261129. Python3.13 fresh locked dependencies in
/private/tmp/marketpulse-ai-20261129-venv; frontend npm ci from existing package lock.
Commands: backend `python -m pytest`; frontend `npm test && npm run build`.
Results: **241 backend passed**, one existing Starlette/httpx deprecation warning,7.63s;
**61 frontend passed /15files**,1.23s; Vite production build **passed**,32modules,491ms.
All model calls in tests are mocked (including HTTP wire test). Existing market/replay,
indicator/strategy/account/backtest suites passed. No orders touched the user's account.

Actual revised approaches/failures: previous temporary runtime was absent and workspace
Python dependency read stalled, so a fresh isolated runtime was used. An initial concurrent
retry test expected exactly one pending response; fast completion validly returned two
accepted cached results with only one provider call. Assertion now allows either pending
or cached terminal state while enforcing a single call. A log-capture attempt ran before
its output directory existed and failed before tests started; the directory was created
explicitly and final logs captured successfully. npm ci reported4moderate dependency
advisories and deprecated transitive packages; lockfile was retained, no unreviewed upgrade.

No OpenRouter key/model configured at inspection, so no live request or schema capability
was verified. User was asked about local configuration without requesting secrets in chat.
No new browser visual pass or hosted CI run claimed. Current limitations include conservative
context-change rejection, interrupted pending requests requiring investigation/new identity,
unverified model compatibility and prose truth beyond structured-reference validation.

Evidence: [backend log](evidence/2026-11-29-ai/backend-tests.txt),
[frontend log](evidence/2026-11-29-ai/frontend-tests.txt),
[build log](evidence/2026-11-29-ai/frontend-build.txt),
[source hashes](evidence/2026-11-29-ai/source-hashes.json),
[AI contract](ai-decisions.md).


## November29 follow-up — remaining browser verification

User requested completion of unfinished first-prompt work. OpenRouter key/model presence
was checked without reading them into output; both remain unconfigured. Asked user to
configure locally, never paste a secret. Created disposable fixture app on8001/5174 using
the deterministic test service with fixed clock and mocked provider. Visible banner identifies
synthetic data; main persistent account not used. CUA verified accepted BUY/indicator and
timestamp references, no-execution label, symbol-switch clearing, missing-data no-action,
replay request disable and return to live. Found panel padding missing and 'Unavailables'
age suffix; corrected AIDecisionPanel and visually rechecked. Full regression suites/build
rerun; see completion results. Source hash updated for the tested panel.
[Browser checks](evidence/2026-11-29-ai/browser-checks.json),
[accepted before spacing fix](evidence/2026-11-29-ai/browser-ai-accepted.jpg),
[corrected rejection panel](evidence/2026-11-29-ai/browser-ai-rejected.jpg).
Real model request remains blocked by missing local key/model; no live capability claim.
No automatic AI execution, commit, push or report edit.

Follow-up results:241backend tests passed/one existing warning (8.08s);61frontend tests passed/15files (1.57s); production build passed/32modules (666ms).


## November29 — actual OpenRouter connection attempts

User supplied local key/model and authorized testing. Values had been entered into tracked
backend/.env.example; moved into ignored backend/.env with mode0600 and restored blank
key/model template values before any publication. Key was never printed. Configured model:
nvidia/nemotron-3-ultra-550b-a55b:free. Two bounded real completion attempts used an explicitly
labeled synthetic fixture, not actual market prices or the user's account. Both failed;
diagnostic retry returned HTTP401, provider message "User not found." Read-only model list
and auth/key checks returned200, and selected model was listed. No model response or schema
validation success, no orders. Endpoint-specific authentication rejection remains unresolved.
[Sanitized result](evidence/2026-11-29-ai/live-provider-probe.json). No commit/push/report edit.


November29 — successful retry after user updated local credentials: one real OpenRouter
request to nvidia/nemotron-3-ultra-550b-a55b:free returned HTTP200 and a HOLD response.
The response passed the required structured JSON validation, with matching symbol,
market timestamp and SMA values. Input was an explicitly labeled synthetic fixture;
this verifies provider access and prompt-requested JSON for this request, not live-market
recommendation quality or native JSON-schema support. No orders executed, secrets printed,
commits/pushes or report changes. Latest sanitized result: docs/evidence/2026-11-29-ai/live-provider-probe.json
(path relative to repository root). Previous401 failures remain documented above.


## November 29, 2026 — automatic AI agreement trading

Request: connect validated AI decisions to opt-in SMA-confirmed simulated execution while
preserving the original SMA-only mode, accounting, replay and backtests.

Changes: new ai_strategy service/router/schema and Vue AITradingPanel; shared strategy
scope/config hooks; application lifecycle/background worker; decision context includes AI
configuration; new backend/frontend tests; README/AGENTS/design/architecture/database,
AI disclosure and [policy documentation](ai-trading.md). No report or commit/push changes.

Decisions: default OFF; exact confirmed SMA/AI agreement; persistent one-time review;
strictly later quote after approval; expiry/context/account/revision safeguards; reuse
transactional paper accounting; cancel pending work on restart; no SMA fallback. Source
and receipt times both constrain execution. All test trades used disposable databases.

Actual failed/revised approach: initial SELL fixtures incorrectly expected 120 then80 after
constant100 closes to create a bearish crossover. That sequence yields equal moving
averages and HOLD. Added a subsequent80 candle to produce the genuine bearish crossing;
kept production equality rules unchanged. Targeted tests then passed.

Verification commands (isolated copy `/private/tmp/marketpulse-ai-20261129`, locked runtime
`/private/tmp/marketpulse-ai-20261129-venv`, required because workspace dependency reads had
stalled): backend `python -m pytest` →257passed,1Starlette/httpx deprecation warning in21.63s;
frontend `npm test` →63passed; `npm run build` →passed (34modules,502ms). Raw logs and source
comparison: [evidence directory](evidence/2026-11-29-ai-trading/). This includes all prior
functionality suites. No indicator formula changed, so no separate reference rerun.

End-to-end mocked test: application postcommit processing → completion → SMA BUY → validated
mocked AI BUY → next eligible125quote →16shares/$8,000cash. Repeated quote and replay leave
one fill. Separate SELL fixture at90 closes16shares →$9,440cash/−$560realized. Independent
arithmetic and observation availability are documented in ai-trading.md. These are synthetic
fixtures, not live provider data or profitability evidence.

New panel verification is jsdom, not a browser pass. No new live model or Yahoo probe was
run, and no hosted GitHub Actions run is claimed. Existing successful real OpenRouter
synthetic-context decision probe does not verify automatic trading. Main account untouched.

## November29,2026 — grounded workstation chatbot

Request: add read-only AI chat grounded in market/indicator/account/trade/backtest records,
with context transparency, saved conversations, failure handling and deterministic tests.

Implementation: chat service/router/schema; additive database initialization; shared OpenRouter
complete() transport; app factory wiring; Vue ChatPanel and17backend/3frontend tests.
Documentation: README/AGENTS/design/architecture/database/AI-USE and docs/chat.md.
No report edits or git commit/push. No trading state mutation or model action tools.

Decisions: one read snapshot; bounded retrieved histories; account/orders/latest backtest
are explicitly global; market/strategy and conversation history are selection-scoped.
Strict JSON answer plus valid section references, with factual-accuracy limitation visible.
Stable request IDs prevent repeat provider calls; one pending request per conversation.
Replay chat uses current saved database/account with explicit cursor limitation.

Actual failures/revisions: initial collection caught a Python SQL-string quoting error in
json_extract; corrected the quoting. Two initial fixture assertions failed: a quote older
than the generated candle quotes could not be the latest source-time quote, and PaperAccount
submit requires keyword arguments. Corrected fixture timing/API invocation; production quote
ordering and account behavior were preserved. Targeted tests then passed17/17 and3/3.

Full regression commands in isolated copy `/private/tmp/marketpulse-ai-20261129` with
`/private/tmp/marketpulse-ai-20261129-venv`: backend `python -m pytest` →274passed,1dependency
warning in22.40s; frontend `npm test` →66passed; `npm run build` →passed in490ms.
[Logs and source comparison](evidence/2026-11-29-chat/). Source copy is used because workspace
runtime reads had stalled previously; no secrets were copied. Frontend evidence is jsdom,
not browser verification. No hosted-CI run is claimed.

Real-provider attempt: first sandboxed request returned provider_unavailable. Network-enabled
retry with configured OpenRouter/nvidia/nemotron-3-ultra-550b-a55b:free succeeded, returning
$10,000 simulated cash and unavailable current AAPL price. Input was a new disposable
simulated account with no observations, not the user's account or live Yahoo data. No trades.
[Sanitized answer/context](evidence/2026-11-29-chat/live-provider.json). This demonstrates
one successful grounded response, not all-question factual reliability.

## November29,2026 — chart-image interpretation

Request: add image-capable model integration, actual current-chart capture, bounded API,
preview/interpretation, strict trading separation, mocked tests and real image verification.

Files: vision service/router, config/env example, Pillow requirements/lock, application factory;
renderer screenshot/MarketChart capture, chartScreenshot helper, VisionPanel/App; backend and
frontend tests; README/AGENTS/design/architecture/vision documentation and AI disclosure.
No report, commit/push or audio changes. No user-account trading or real market test fixtures.

Verification: full backend `python -m pytest` →291passed,1dependency warning in22.39s;
frontend `npm test` →70passed; `npm run build` →passed in489ms. Source-matched isolated copy
`/private/tmp/marketpulse-ai-20261129` and interpreter `/private/tmp/marketpulse-ai-20261129-venv`.
[Logs/hashes/image/provider evidence](evidence/2026-11-29-vision/).

Actual revised approaches: current text model catalog entry advertises text only, so added
separate vision configuration. NVIDIA and Particle image models initially returned incomplete
responses under the shared1500-token budget; Gemma returned unavailable. Increased only vision's
output budget to6000; retained text defaults. Particle retry returned actual HTTP429. All failed
results remain saved. The service never silently substitutes text-only analysis. Initial Vite
localhost launch was blocked by sandbox EPERM; approved localhost launch worked. Workspace pip
stalled while importing existing files and was interrupted; the working isolated installer
successfully installed Pillow13.0.0 into the project environment. The isolated tests use that
same pinned version. These are actual failures/revisions, not fabricated evidence.

Browser verification used a clearly labeled synthetic fixture at localhost5175 and disposable
backend on8002. Observed chart/volume/SMAs/BUY marker, Analyze Chart, frozen preview, loading,
and actual provider error states. Image SHA256/size and metadata were recorded by an isolated
transport observer, without keys. Application code itself does not persist submitted images.

Final real-provider result: OpenRouter `nvidia/nemotron-3.5-super-vl:free` completed successfully
with HTTP200/finish_reason stop using the6000-token vision budget. It described rising candles,
blue SMA20 above orange SMA50, a BUY marker, rising volume, legible113.30price label and
synthetic/not-live caveats. The metadata did not contain these prices or OHLC arrays; the
actual PNG was sent in the image content part. The retained PNG, transmitted image and result
share the same SHA256. This was real model inference on an explicitly synthetic browser chart,
not live Yahoo data, mathematical indicator verification or a profitability demonstration.
The successful model and60second timeout were added to ignored local backend/.env; existing
text-model settings and keys were preserved. Restart the backend to load them.

Browser verification observed the returned interpretation in the real VisionPanel after
capture/preview/loading/error states. This was an isolated fixture, not a full main-dashboard
browser regression. [Actual captured image](evidence/2026-11-29-vision/synthetic-chart.png),
[transmission metadata](evidence/2026-11-29-vision/transmission.json),
[provider result](evidence/2026-11-29-vision/live-provider.json), and
[transport status](evidence/2026-11-29-vision/provider-transport.json) retain the evidence.
Earlier unsuccessful models/requests remain separately recorded. Provider availability,
free-tier limits and model accuracy remain limitations.

## November29,2026 — native Live Voice

Request: genuine bidirectional audio API, WebRTC preferred, backend credential/session
management, scoped read-only workstation context, microphone controls, cleanup and tests.
User subsequently supplied/replaced an OpenAI key and authorized using the new local value.

Changes: voice service/router/lifecycle schema; Settings/env example; database/app lifespan;
reusable browser liveVoice transport and VoicePanel; App integration; backend/frontend tests;
README/AGENTS/design/architecture/database/voice documentation and AI disclosure.
No report changes, commits/pushes or final submission work.

Actual failure and fix: initial full backend run had304passes/2failures. Existing tests inject
SQLite read failures; voice shutdown propagated those failures and interrupted app teardown.
Added an in-memory remote-call map and database-independent hangup fallback, plus regression
coverage. Also added malformed-provider-SDP cleanup and explicit creation timeout. Earlier
failure log is retained. Final full run passed308tests with one dependency deprecation
warning in22.62s. Frontend passed80tests; build passed in521ms.
Commands: backend `python -m pytest`, frontend `npm test`, `npm run build` in isolated copy
`/private/tmp/marketpulse-ai-20261129` using the locked test runtime and source comparison.
[Logs and source hashes](evidence/2026-11-29-voice/). No hosted CI run is claimed.

Real-provider evidence: actual new key → GET model gpt-realtime-2.1 →HTTP200. Browser fixture
at localhost5176/8003 used a disposable simulated account. Start reached microphone permission
requesting, but no media stream was obtained. Native Codex app access is unavailable to
automation; user was asked to allow permission and speak. A frontend source refresh reset the
pending state during verification. No provider call or actual incoming/outgoing audio was
verified. This is explicitly incomplete live verification, separate from all mocked tests.
The fixture never placed orders. [Access result and browser limitation](evidence/2026-11-29-voice/).

## November29,2026 — microphone permission follow-up

User reported that no microphone permission prompt appeared in the embedded browser.
Added a20second permission timeout with regular-browser/site-permission guidance, an explicit
unavailable-media-API error, and cleanup of tracks granted after timeout or cancellation.
Modified liveVoice service/test and README/voice/evidence/AI-use documentation.

Actual revised approach: the first targeted run had8passes/1failure because an existing
late-permission test asserted before the new cancellation path's cleanup microtask ran.
Awaited pending promise callbacks in that test; the final full suite below passed.
Two CUA native-browser navigation attempts were interrupted by user activity, so automation
did not open the test page there. User opened localhost5176 directly and confirmed that a
microphone prompt appeared. The disposable backend recorded successful native audio SDP
offer/answer signaling and a confirmed provider hangup. This proves actual provider signaling
and cleanup. After being asked to allow microphone access, speak “How much simulated cash
do I have?” and report connectivity/audible output, the user replied “Connected and heard
a reply.” This is user-confirmed real-browser voice evidence, not an automated audio-content
assertion. No exact spoken answer or RTP diagnostics were retained; physical mute/unmute
remains unverified. [User verification record](evidence/2026-11-29-voice-permission/user-verification.json).

Commands in source copy `/private/tmp/marketpulse-ai-20261129` using the isolated locked
runtime: backend `python -m pytest` →308passed,1existing deprecation warning in25.18s;
frontend `npm test` →81passed; `npm run build` →passed in575ms. SHA256 comparison confirms
all111tested source/configuration files equal the workspace. [Logs and hashes](evidence/2026-11-29-voice-permission/).
No hosted CI run, user-account trades, report edits, commits or pushes occurred.

## November 30, 2026 — final integrated implementation audit

**Prompt/scope.** The user requested verification across Parts 4.1–4.3, actual provider
and browser evidence, full automated checks, clean setup, security review and current
documentation. Preserve existing functionality; do not create a report, commit, push or
submission video. The current result is qualified, not an unconditional completion claim.
[Requirement matrix and detailed results](part-4.3-review.md).

**Changes and generated files.** Updated `MarketChart.vue` and its tests to label screenshot
provenance; `chat.py`/`test_chat.py` for an independent output budget; `BacktestPanel.vue`
and its tests for selection-scoped errors; `App.vue` for the Part 4.3 footer; `.env.example`
for configuration guidance. Updated README, AGENTS, design, architecture, database, chat,
vision and AI-USE documentation. Added the review and dated evidence directory, including
disposable audit harness/trace scripts, logs, screenshots, source hashes and sanitized JSON.
The larger existing Part 4.3 working tree was preserved. No database migration was needed.

**Actual failures → evidence → decision.** The full-app screenshot labeled synthetic
candles LIVE; both the captured PNG and real model description exposed the error. Capture
now derives simulated/recorded labeling from stored candle provenance, with replay taking
precedence. Relevant generated code in `frontend/src/components/MarketChart.vue`:

```js
const provenance=[...new Set(props.candles.map(row=>row.data_mode))]
const mode=metadata.mode==='replay'?'replay':provenance.includes('simulated')?'simulated':provenance.includes('recorded')?'recorded':metadata.mode
```

Five regression cases and a second real image request verified the corrected label.
Pre-fix image/response evidence remains saved. The model also misread a timestamp: successful
vision transport does not prove exact visual interpretation. Chat's broad request exceeded
the original 1,500-token output budget; a dedicated 6,000-token budget fixed that capacity
limit without changing decision requests. The next broad request timed out; later concise
questions succeeded. Both failures remain recorded. A SPY backtest error stayed visible
after switching to MSFT; clearing selection errors and ignoring old in-flight failures
fixed it, verified by regression tests and a real browser recheck.

**Automated verification.** Fresh locked dependencies in
`/private/tmp/marketpulse-final-20261130` (Python 3.13.15, Node 24.20.0, npm 11.19.0):

- `cd backend && MARKETPULSE_FEED_ENABLED=false ../.venv/bin/python -m pytest`:
  **309 passed**, zero failures, one existing Starlette/httpx warning, 23.41 seconds.
- `cd frontend && npm test`: **87 passed in 20 files**, 1.38 seconds.
- `cd frontend && npm run build`: **passed**, 42 modules, 555 ms.
- `cd backend && ../.venv/bin/python scripts/verify_references.py`: 360 reference points,
  max absolute error 2.3283064365386963e-10 USD, below 1e-9 tolerance; Fraction and pandas
  references agree with batch/incremental calculations. Exact Decimal equality remains
  the crossover rule. `pip check`: no broken requirements.

[Raw output and artifacts](evidence/2026-11-30-final/),
[tested-source comparison](evidence/2026-11-30-final/source-hashes.json).
Only documentation/configuration comments changed after the passing final runs.

**Actual provider versus recorded versus mocked.** A 35-second real yfinance probe received
35 AAPL observations and produced two one-minute candles. Recorded reprocessing preserved
source/receipt timestamps, duplicate identities and immutable ordering. At the decision
request the saved input was stale and lacked SMA history, so the API persisted a rejected
NO_ACTION with no model call/order and unchanged $10,000 cash. A separate synthetic full
agreement trace used mocked BUY/SELL responses: 16 shares bought at the later $125 quote,
sold at a later $90 quote, ending $9,440 with realized loss $560. This demonstrates engine
accounting/timing, not a real-market model-driven trade or profitability.

Real OpenRouter chat correctly answered six facts from saved disposable records and
restored conversation history. Real OpenRouter vision received the actual chart PNG and
returned an interpretation; transmitted hash, image and response are saved. Native voice
evidence remains the November 29 real SDP/hangup plus the user's “Connected and heard a
reply” report. No new microphone session or independent audio-content/packet measurement
was performed today. These evidence categories remain separate.

**Browser observations.** The complete application ran on isolated ports 5177/8004 with
a visible synthetic-data/disposable-account banner. Verified candles, SMA lines and
markers/toggles, volume availability/bars, feed status, account/manual orders/partial sale,
AI enable/disable/rejection, real chat and vision, idle voice controls, backtest equity and
trade history, replay play/pause/resume/restart/stop/live return, backend reconnect, and a
390-pixel layout without horizontal overflow. Browser manual accounting ended at cash
$9,440, six shares with $600 basis, realized $40; a synthetic $90 mark gives unrealized
−$60 and equity $9,980. The backtest ended $9,440 with two fills/one round trip and 7.2%
maximum drawdown. An initial exact-result comparison failed only because a valuation
quote changed snapshot ID 61→62; repeated runs at snapshot 62 matched exactly. Empty SPY
history produced a clear error. Replay/model questions/backtests did not add account fills.
Native `<summary>` controls required AX/text targeting rather than Playwright button roles;
that automation mismatch was not classified as an application failure.
[Browser checklist](evidence/2026-11-30-final/browser-checks.json).

**Setup, integrity and CI.** Fresh current-source startup passed health/WebSocket/automatic
SQLite initialization with optional providers absent. A full local clone initially stalled
and was interrupted; a clean shared-object full checkout succeeded and started the committed
Part 4.2 application. There is no Part 4.3 commit to check out yet. All 22 tables in a
SQLite-aware disposable backup retained hashes after two initializations; integrity and
foreign-key checks passed. Current-file scans found no tracked local database, .env,
dependency directory or configured secret. This is not an exhaustive historical secret audit.
GitHub run [44446611658](https://github.com/FetrowSchool/Marketpulse/actions/runs/44446611658)
actually succeeded for Part 4.2 HEAD `9d1d3d381062e1f74aa79706c82f3821ea9fdc28`.
The local push/PR workflow matches that version. No hosted Part 4.3 run is claimed.

**Uncertainty/outstanding work.** No complete real-market crossover → real AI agreement →
automatic fill has been demonstrated. Audio semantic accuracy and physical mute behavior
were not independently measured. Four moderate npm development dependency advisories
remain: compatible `npm audit fix` changed no lock entries and no forced override was
applied. Provider latency/availability, imperfect visual/natural-language interpretation,
quote-only volume and simplified simulated fills remain limitations. Publishing current
code/hosted CI and report/video preparation await explicit instruction. Report hash and
Git HEAD remain unchanged.

## December 2, 2026 — active bot presentation walkthrough

**Request and decision.** The user wanted a more active AI bot to show off after diagnosis
showed the live bot correctly waiting for a new completed-candle crossover. Added an
on-demand, explicitly labeled demo rather than altering the live confirmation/freshness
policy. It uses synthetic observations, scripted model replies and a separate temporary
$10,000 account. No real-model inference or live-market trading success is claimed.

**Generated changes.** Added `backend/app/services/ai_demo.py`, its six tests, and
`POST /api/ai-strategy/demo` in the existing router. Narrow class policies in strategy,
AI decision and AI agreement services let private demo subclasses accept simulated/demo
context; their production defaults remain unchanged and cannot be selected by API input.
The service reuses actual normalization, constructed candles, SMA calculations, structured
response validation, agreement checks and the paper ledger. Added `AITradingDemo.vue`, five
component tests, and integration/waiting guidance plus one panel test. Documentation updated
in README, AGENTS, design, architecture, database, AI trading rules and AI-USE.

The demo rejects unknown input fields, uses no application DB reference, injects a scripted
provider and removes its temporary database after generating twelve deterministic frames.
Generated code expresses the boundary in `ai_demo.py`:

```python
class _DemoDecisions(AIDecisions):
    accepted_context_modes = ('demo',)
    accepted_data_modes = ('simulated',)
    accepted_feed_states = ('demo',)
```

The ordinary `AIDecisions` defaults still allow only live context and live/delayed source
provenance. Tests verify those defaults and rejection of simulated/demo context in the live
service. Invalid scripted responses fail closed instead of being displayed as successful
decisions. Normalization retains `data_mode=simulated`, fixture payload metadata and an
explicit synthetic source label despite reusing the Yahoo-shaped message schema.

**Actual tests.** Full suites ran in `/private/tmp/marketpulse-demo-20261202`, using the
locked audit Python/node dependencies installed November 30. No new dependency installation
or version change was made. A workspace targeted command stalled during imports; the source
copy avoided those dependency/filesystem stalls. All **124** compared runtime/test/config
files matched workspace SHA256 values.

- Backend `MARKETPULSE_FEED_ENABLED=false ../.venv/bin/python -m pytest`: **315 passed**,
  one existing Starlette/httpx deprecation warning, **24.18 seconds**.
- Frontend `npm test`: **93 passed in 21 files**, **1.63 seconds**.
- Frontend `npm run build`: **passed**, 44 modules, **552 ms**.
- The six new backend tests cover known arithmetic/crossovers/later quotes, provenance,
  deterministic repeated output and cleanup, unchanged main DB, no provider calls,
  preserved production gates and invalid-response failure.
- Browser-instance database hashes for all **22** tables matched before/after demo playback,
  restart and another run. No main-account rows were created by the demo.

[Logs, source comparison and traces](evidence/2026-12-02-bot-demo/).

**Browser observations.** Complete app on isolated ports 5178/8005, feed disabled and no
AI credentials: Run bot demo, progress, pause/resume, twelve-step completion, chart/SMA
arrows/fill markers, restart resetting to $10,000, history and close all worked. BUY/HOLD
and SELL/BUY examples skip. Matching BUY opens 16 shares at a later $125 quote, cash $8,000;
matching SELL closes at a later $90 quote, cash/equity $9,440 and realized loss $560.
Playback also worked in Replay mode with live trading controls disabled. The 390px layout
had document width 390 and readable stacked decision cards; the viewport was reset. No
browser console errors appeared in the focused check. Screenshots are retained.

**Deployment and revised verification approach.** Reloaded the running normal backend
after checking there was no pending AI review, and updated its source-matched frontend.
The existing enabled AAPL/1m bot configuration and saved account were preserved; no demo
orders were placed in that account. The actual localhost5173 app completed the twelve-step
demo while its live Yahoo feed/chart continued separately. The first browser completion
wait reached the driver's roughly 15-second deadline before the 22-second animation ended;
a fresh state showed normal step-10 progress and a subsequent check observed completion.
This was a driver wait limit, not an application failure.

**Limits.** This deterministic presentation does not make real AI trading more frequent,
validate provider availability, or demonstrate investment performance. Real automation
remains independently opt-in and waits for valid new crossovers. Demo volume is omitted,
the scenario is fixed AAPL/1m, and its temporary audit records do not persist after the
response. Report, Git commit and push were left untouched.

## December 2, 2026 — combined chart analysis and decision workflow

**Request and implementation.** The user asked to combine AI Decision Support with Chart
Analysis so a decision follows image analysis automatically. The dashboard now has one
Chart Analysis & Decision panel. One explicit Analyze Chart click captures the displayed
image, requests vision interpretation, and then requests a validated BUY/SELL/HOLD
recommendation for the captured symbol and interval. The existing backend APIs and strict
validation/execution boundaries remain unchanged; this is a sequential frontend workflow.

Updated `VisionPanel.vue`, `App.vue`, the combined component tests and responsive layout
CSS. Removed the separate `AIDecisionPanel.vue` and migrated its meaningful tests into the
combined panel suite. The panel shows both provider configurations, the frozen image,
interpretation, recommendation/NO ACTION, referenced market timestamps and validation reason.
Vision failure prevents the second request. Replay, recorded and simulated captures keep
image interpretation available but do not request a live recommendation. Missing decision
configuration preserves the interpretation and explains why the next stage is unavailable.

**Safeguards and generated code.** Selection changes and unmount cancel requests and ignore
late responses. Each request owns its timeout/controller. Provider-status requests are
bounded and independently displayed. Decision retries preserve the original request UUID
and do not capture or submit another image. Pending responses may legitimately omit scope
metadata; accepted responses must match the captured symbol and interval. A relevant
generated check in `frontend/src/components/VisionPanel.vue` is:

```js
if(data.status==='accepted'&&(data.symbol!==metadata.symbol||data.interval!==metadata.interval))throw Error('Decision response is missing selection metadata. Retry with the same identity.')
```

The visual interpretation is not passed into the trading engine or treated as a verified
signal. Neither stage enables automation or submits orders. The image is frozen at capture;
the decision service reads the latest saved backend snapshot after vision completes, so
its timestamps and covered range can differ. The interface explains that distinction.

**Actual automated checks.** Tests ran in `/private/tmp/marketpulse-combined-20261202`,
reusing the locked audit dependencies installed November 30, with deterministic mocked
provider traffic and disposable databases:

- Backend `MARKETPULSE_FEED_ENABLED=false ../.venv/bin/python -m pytest`: **315 passed**,
  one existing Starlette/httpx deprecation warning, **24.84 seconds**.
- Frontend `npm test`: **117 passed across 20 files**, **1.56 seconds**.
- Frontend `npm run build`: **passed**, 42 modules, **526 ms**.

[Backend output](evidence/2026-12-02-combined-analysis/backend-tests.txt),
[frontend output](evidence/2026-12-02-combined-analysis/frontend-tests.txt),
[build output](evidence/2026-12-02-combined-analysis/frontend-build.txt).

**Actual failed/revised approaches.** An initial targeted frontend run had 25 passes and
one failure: the cleanup assertion counted a native jsdom `<details>` toggle timer. Flushing
that toggle before asserting application timer cleanup corrected the test; it was not an
application cancellation defect. Browser inspection also exposed a real layout problem:
an expanded observation identity containing a long hash widened a 390px page to 461px.
Using constrained `minmax(0, ...)` grid tracks fixed the layout; the recheck measured both
viewport and document width at 390px. Before/after screenshots are retained.

**Actual browser checks.** The complete app ran on isolated ports 5179/8006 using 35
previously recorded Yahoo observations and two constructed candles, with mocked vision
responses. Successful image interpretation automatically initiated the decision request.
An injected first-attempt HTTP 503 displayed a decision error while preserving the image;
Retry decision reused the same request ID and made no second image request. The actual
backend freshness check then rejected the old recorded input as stale and displayed
NO ACTION. A second Analyze Chart attempt injected a vision timeout and made no decision
request. Replay loaded 71 events at 100×; its image interpretation completed without a
live decision request. Changing symbols cleared the previous result. Mobile controls and
the corrected grid were inspected, and the focused console check contained no errors.
[Request trace](evidence/2026-12-02-combined-analysis/browser-request-trace.json),
[combined result](evidence/2026-12-02-combined-analysis/browser-result.jpg),
[mobile before](evidence/2026-12-02-combined-analysis/browser-mobile.jpg),
[mobile corrected](evidence/2026-12-02-combined-analysis/browser-mobile-fixed.jpg).

**Source and persistence checks.** All 122 compared runtime/test/configuration files in
that tested source copy matched the workspace. The isolated browser database retained
identical hashes for observations, simulated account, positions, orders, fills and both
strategy configurations. One expected AI attempt persisted as rejected for stale data.
The initial comparison script used dictionary rows against a tuple-row baseline and an
incorrect column name; matching the baseline serialization and actual schema confirmed
unchanged records. [Source comparison](evidence/2026-12-02-combined-analysis/source-hashes.json)
and [browser verification](evidence/2026-12-02-combined-analysis/browser-verification.json).

**Running app.** Updated the existing localhost5173 frontend source snapshot and reloaded
it in the browser. The combined panel, both configured providers and single Analyze Chart
action were visible; the standalone decision panel was absent. No backend restart or
automation setting change was needed. No inference was requested from this normal instance
for the deployment check. [Running app screenshot](evidence/2026-12-02-combined-analysis/running-app.jpg).

**Evidence boundaries.** Browser observations used recorded market input, mocked vision
and an intentional transport failure; they do not establish a new successful real-model
request or a live-market recommendation. No orders or user-account changes were made by
this verification. Existing model latency, strict context-change rejection, missing/stale
data and visual-interpretation uncertainty remain. Report, Git commit and push were left
untouched.


## December 2, 2026 — decision provider timeout recovery

**Request and diagnosis.** The user reported provider timeouts in the combined panel.
Read-only inspection found three existing terminal `provider_timeout` attempts (IDs 1–3).
The error originates from the backend's bounded model request, while the browser allows
that deadline plus 15 seconds. The configured model was OpenRouter's
`nvidia/nemotron-3-ultra-550b-a55b:free`; its current catalog describes optional reasoning
with a high default and support for disabling it. A timeout does not establish whether
provider queueing or inference dominated the wait.

**Changes and decisions.** Added `MARKETPULSE_AI_DECISION_REASONING=auto|off` (default `auto`)
and the safe example variable. Local configuration uses `off` after the capability check.
Only structured decision requests send `reasoning: {enabled: false}`; chat and vision keep
their prior behavior. The selected model, 1,500-token output budget and 20-second local deadline
remain unchanged. Completed candles use a compact `columns`/`rows` representation in the
model prompt; all normalized values are preserved, while the full original context remains
persisted and hashed. The prompt asks for a concise two-sentence explanation.
[Official reasoning configuration](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens).

The frontend now offers **Try decision again** for terminal transient provider failures.
That explicit request uses a new UUID and a new backend snapshot, preserves the screenshot
and interpretation, and leaves the old rejected attempt immutable. Uncertain browser errors
and pending results continue with the same UUID. No automatic requests or extra image
analysis are introduced. Timeout text explains the configured limit and lack of a valid
decision; the decision loading state shows its deadline. Stale-data rejection still blocks
recommendations rather than offering a bypass. Relevant generated identity handling:

```js
if(transientFailure.value){requestId.value=null;recommendation.value=null}
```

Changed configuration/example, OpenRouter decision transport/prompt, backend tests,
`VisionPanel.vue`/tests, README, AI-use disclosure and decision documentation. No schema or
accounting change was needed. Shared transport compatibility with chat is tested.

**Actual failed and revised approach.** The prior combined panel only allowed same-ID
recovery for uncertain/pending outcomes. A completed provider-timeout rejection therefore
forced users to repeat image analysis. The new explicit fresh decision attempt fixes that
interaction while preserving idempotent uncertain-response recovery. Raising the timeout
alone was not used as the solution: the original quote must still pass freshness and full
context validation after the model responds.

**Actual provider diagnostic.** A request using previously saved real workstation context
compacted its JSON from **29,571 to 17,556 characters**. The same model, with reasoning off,
returned complete HOLD JSON in **3.627 seconds**, passing schema and exact timestamp/SMA
reference checks. It used a 20-second timeout. No orders were submitted. This is a successful
real-provider diagnostic, not an accepted fresh recommendation: the source context was old,
and no current-data freshness or automated-trade claim is made.
[Recorded diagnostic](evidence/2026-12-02-decision-timeout/live-provider-probe.json).

**Actual automated checks.** Full suites ran in `/private/tmp/marketpulse-timeout-20261202`
using the locked November 30 dependency runtime; no dependency/model package changes:

- Backend: **320 passed**, one existing Starlette/httpx warning, **29.06 seconds**.
- Frontend: **122 passed across 20 files**, **2.80 seconds**.
- Production frontend build: **passed**, 42 modules, **937ms**.
- Earlier targeted combined-panel check: **35 passed**, 1 file, **761ms**, in the prior
  isolated combined-analysis copy. New cases verify each transient failure, new UUIDs,
  preserved screenshot/no repeated vision, no automatic retry, deadline display and
  same-ID recovery after uncertain delivery of a fresh attempt.

[Backend output](evidence/2026-12-02-decision-timeout/backend-tests.txt),
[frontend output](evidence/2026-12-02-decision-timeout/frontend-tests.txt),
[build output](evidence/2026-12-02-decision-timeout/frontend-build.txt).

**Live API and browser verification.** After a graceful backend reload with no AI review
in flight, `/api/ai/status` reported decision reasoning off and the same model/20-second
limit. One recommendation-only request through the running API returned parsed provider
JSON in **3.465 seconds**, then correctly rejected `market_or_account_context_changed` as
new observations arrived. It did not time out or place an order. Existing enabled strategy
configuration was preserved. [Live API result](evidence/2026-12-02-decision-timeout/live-api-check.json).

A separate browser on localhost5180/8007 used actual recorded Yahoo chart data, mocked
vision and an injected terminal provider timeout. It displayed the 20-second message,
NO ACTION and Try decision again. Clicking once retained the image/interpretation and sent
a different decision UUID without another vision request; the real stale-data guard then
rejected the recorded context. The trace contains one image request and two distinct decision
identities. The temporary account remained $10,000 with no positions, orders or fills;
no console errors were observed. [Browser trace](evidence/2026-12-02-decision-timeout/browser-request-trace.json),
[timeout screenshot](evidence/2026-12-02-decision-timeout/browser-timeout.jpg),
[retry result](evidence/2026-12-02-decision-timeout/browser-retry-result.jpg).
All 122 compared runtime/test/config files matched workspace and tested-source hashes;
report.md retained its prior hash. [Source comparison](evidence/2026-12-02-decision-timeout/source-hashes.json).

The first public capability lookup with system Python failed certificate verification;
the app's certificate-verified httpx client succeeded without disabling TLS checks. An
initial test launch preceded completion of the isolated source/dependency setup and could
not find its interpreter; it was rerun after setup, then both full suites passed as recorded.

**Limits.** Provider delays remain possible; response speed from one probe is not a
latency guarantee. Optional reasoning support is model-specific. Source freshness,
indicator consistency, context identity, no-execution boundaries and replay isolation
remain enforced. Report, Git commit and push were left untouched.

## December 2, 2026 — manual advisory decisions with stale or missing indicators

**Request.** After repeated stale-indicator rejections, the user asked the manual panel to
give a decision regardless. The new explicit `policy=advisory` path evaluates the latest
saved snapshot even when quotes/indicators are old, incomplete, replayed or the feed is
offline. Data quality becomes visible warnings. Default `strict` behavior remains in place
for the automatic AI strategy; an additional bot guard rejects any advisory result.

**Changes.** Updated backend `ai_decisions.py`, `routes/ai.py`, `ai_strategy.py`, their tests,
frontend `VisionPanel.vue` and tests. Updated README, AGENTS, design, architecture, database,
AI decision/vision documentation and AI-use disclosure. No schema migration, provider/model
configuration change, dependency change, report edit, commit or push was made.

Valid model output still needs a supported action, explanation, correct symbol and exact
snapshot references. Truly missing SMA/timestamp values are explicit nulls. A valid advisory
result is accepted for display, with model origin and `trading_eligible=false`. If a provider
or validation failure occurs, the rejected attempt is preserved and the display shows HOLD
with `recommendation_origin=application_fallback`; it does not fabricate an AI response.
Uncertain browser delivery shows the same honest local fallback and retries the same key.
Explicit retries of terminal failures create a new key without another image request.
Advisory fingerprints include policy while old strict identities remain compatible.

Relevant generated bot guard:

```python
elif result.get('policy','strict')!='strict':reason='advisory_result_not_executable'
```

**Automated verification.** Full suites used `/private/tmp/marketpulse-advisory-20261202`
and the locked November30 dependency runtime. All122 compared runtime/test/config files
matched workspace/tested/deployed source hashes. No fresh dependency install was claimed.

- Backend: **344 passed**, one existing Starlette/httpx warning, **26.41 seconds**.
- Frontend: **130 passed across20files**, **1.77 seconds**.
- Production build: **passed**, 42 modules, **527ms**.
- New tests cover stale-indicator advice with fresh quotes, fully stale context, nullable
  missing references, offline/replay context, immutable snapshots while data advances,
  actual warning labels, provider/invalid-response fallback, policy identity separation,
  unchanged strict gates, no account mutations and bot refusal of advisory results.

[Backend tests](evidence/2026-12-02-advisory/backend-tests.txt),
[frontend tests](evidence/2026-12-02-advisory/frontend-tests.txt),
[build](evidence/2026-12-02-advisory/frontend-build.txt),
[source comparison](evidence/2026-12-02-advisory/source-hashes.json).

**Mocked browser verification.** Ports5181/8008 used35actual recorded Yahoo observations,
a separate $10,000 account and visibly mocked AI. One Analyze Chart click showed accepted
BUY alongside stale quote/feed/missing SMA/stale indicator warnings. Another attempt injected
a model timeout and showed HOLD explicitly labeled Application fallback · no AI recommendation.
Try decision again returned model HOLD while retaining the image. The trace contained two
image requests and three distinct decision requests. No console errors, orders, fills or
positions were observed in the disposable account.
[Trace](evidence/2026-12-02-advisory/browser-request-trace.json),
[verification](evidence/2026-12-02-advisory/browser-verification.json),
[stale advice](evidence/2026-12-02-advisory/browser-stale-advice.jpg),
[fallback](evidence/2026-12-02-advisory/browser-fallback.jpg).

**Actual real-provider/browser result.** In the normal localhost5173 app, Analyze Chart sent
an actual current chart screenshot to OpenRouter's configured image model, then called the
configured text model. Vision returned an interpretation of candles, SMA lines and markers.
The real text model returned **HOLD**, accepted as advisory with exact saved timestamp/SMA
references despite source age41.034198seconds and unavailable-feed warnings. The decision
was persisted as attempt10 with model origin; it was not an application fallback and had no
associated automatic-strategy review. No recommendation-only browser action placed an order.
The configured models were `nvidia/nemotron-3.5-super-vl:free` for vision and
`nvidia/nemotron-3-ultra-550b-a55b:free` for decisions. This establishes actual provider/UI
functionality on old data; it does not establish trading performance or execution approval.
[Recorded real result](evidence/2026-12-02-advisory/live-browser-result.json),
[actual app screenshot](evidence/2026-12-02-advisory/live-browser-advice.jpg).

**Actual revised deployment approach.** A backend reload stalled during workspace imports,
leaving the browser temporarily disconnected. The process was stopped and replaced with
the tested source copy on port8000. That launcher reads the existing ignored AI configuration
into process memory and points to the same workspace database; secrets were neither copied
nor printed. Startup succeeded, saved history/account reloaded, and the bot configuration
matched before/after. Frontend source was synchronized to its existing Vite runtime snapshot.
Both isolated verification servers were stopped after checks; the normal app remains running.

**Limits.** Manual advisory signals can use old/incomplete information and are not automatic
trading eligibility. Replay advice describes saved backend state, not the playback cursor.
Vision still needs a successful image interpretation before its automatic decision stage;
unmatched recorded/simulated captures remain interpretation-only. Provider failure cannot
be turned into a genuine AI answer, so its visible HOLD is deliberately application-origin.
