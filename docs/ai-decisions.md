# AI decision support — Part 4.3, November 29, 2026

The decision API returns recommendations only. It cannot call account order methods,
change strategy configuration, broadcast fills, or execute simulated/real trades.
SMA automation and the subsequently implemented AI agreement bot remain separate,
explicitly enabled services. Chat, vision and voice are documented separately.

## Combined chart workflow — December 2, 2026

The dashboard now presents a single **Chart Analysis & Decision** panel. Analyze Chart
first sends the displayed image to the vision endpoint. A successful interpretation then
automatically requests this decision endpoint using the captured symbol/interval, without
another button click. The image interpretation is displayed separately and is not supplied
as a trading signal, prompt or trusted numeric input to the decision service.

The recommendation uses a new backend snapshot after image analysis completes. It does
not necessarily describe the screenshot's exact timestamp, pan range or visible candles.
The interface explains this distinction and shows capture and referenced market timestamps.
Manual requests now use `policy=advisory`: stale indicators/quotes, a disconnected feed,
missing values and subsequent market changes are disclosed rather than blocking a model
recommendation. Replay uses the latest saved backend snapshot for the selected symbol,
not the replay cursor; the interface labels that distinction. Recorded/simulated chart
captures still stay interpretation-only when their context cannot be matched to that snapshot.
Automatic trading retains the separate default `strict` policy and freshness gates.

Decision-only retry retains the same request ID after uncertain transport failures or a
pending response. A terminal `provider_timeout`, `provider_unavailable`,
`provider_incomplete_response` or `provider_rate_limited` result instead offers **Try decision
again**. That explicit action uses a new request ID and a new backend snapshot; the rejected
attempt stays immutable. Both paths preserve the existing image and interpretation without
repeating vision. There are no automatic retries. The loading state shows the configured
decision deadline, and a provider timeout explains that no valid decision was returned.
Starting a new analysis is an explicit new workflow. Changing symbol, interval or presentation mode
clears both outputs and invalidates outstanding callbacks. Closing/unmounting aborts pending
browser requests; an already accepted backend request can still finish and remain audited.

## Configuration and provider

OpenRouter is the supported provider, using HTTPS POST
`https://openrouter.ai/api/v1/chat/completions`. No model is silently selected and no
credential is bundled. Configure these in ignored `backend/.env` or process environment:

```dotenv
MARKETPULSE_AI_PROVIDER=openrouter
MARKETPULSE_AI_MODEL=
OPENROUTER_API_KEY=
MARKETPULSE_AI_TIMEOUT_SECONDS=20
MARKETPULSE_AI_DECISION_REASONING=auto
```

Fill model/key locally, never in chat or source control. Restart the backend after changing
configuration. Process environment takes precedence. Only these AI variables are read from
backend/.env, using simple KEY=value lines with optional surrounding quotes; interpolation,
export statements and inline comments are not supported. Existing market settings still use
process environment. Key is excluded from Settings repr and all status responses. Unsupported
providers fail configuration explicitly. Timeout must be 1–120 seconds. No dependencies added.

`MARKETPULSE_AI_DECISION_REASONING` accepts `auto` (default) or `off`. `auto` omits a reasoning
option and preserves model/provider defaults. `off` sends `reasoning: {enabled: false}` only
for structured decision requests. Use it only with a model that supports disabling reasoning;
chat and vision retain their existing behavior. OpenRouter documents the option in its
[reasoning-token guide](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens).
This does not disable JSON or reference validation; strict trading requests also retain
freshness and context-change validation. The
1,500-token decision output budget and configured timeout remain bounded and unchanged.

The selected model is asked for JSON in its prompt. Native schema mode is deliberately not
requested: support has not been verified for any configured model. OpenRouter's
[official structured-output documentation](https://github.com/OpenRouterTeam/docs/blob/main/guides/features/structured-outputs.mdx)
notes model/provider differences. Local validation is always mandatory. The adapter rejects
HTTP errors, incomplete completions, nontext content and oversized responses; there are no
automatic billable retries or fallback models. Transport and total-call timeouts are bounded.

## API and transmitted context

`GET /api/ai/status` returns configured provider/model, configured flag, timeout, output
mode and execution_enabled=false. Configured does not imply provider reachability.

`POST /api/ai/decision` accepts only:

```json
{"request_id":"unique-request-identity","symbol":"AAPL","interval":"1m","mode":"live","policy":"advisory"}
```

Supported symbols/intervals match existing APIs. Omitted policy means `strict`; only
`strict` and `advisory` are accepted. Strict replay requests remain rejected. Clients cannot
supply prompts, prices,
account values or indicator values. The service reads one SQLite snapshot for:

- Latest source-time quote, observation ID/revision, provenance, source/receipt timestamps.
- Source and receipt age, feed state and unverified market-session qualification.
- Up to60 recent completed constructed candles with OHLC, available volume and lineage IDs.
- Existing backend SMA20/SMA50 results and latest confirmed crossover (which can be absent).
- Simulated cash, positions with their saved valuation provenance, realized/unrealized P/L.
- Persisted SMA strategy configuration and current runtime suspension status.

Unpriced valuations stay null; saved position marks retain timestamps/age. Raw provider
payloads, account order histories, personal details and credentials are not sent. The
context is a snapshot, not a continuously updated advisory feed. Persisted data_mode=delayed
can coexist with fresh status=real_time_unverified; both are disclosed, not relabeled live.

For the model prompt, completed candles are encoded as a `columns` list plus corresponding
`rows`, reducing repeated JSON keys while preserving every normalized candle field/value.
The full original object snapshot is still persisted, hashed and used for validation. The
model is asked for a two-sentence explanation; no observations or required references are
removed to achieve this reduction.

The synchronous FastAPI route runs in its worker pool. SQLite work and the bounded model
request therefore do not block the main streaming event loop. No DB transaction is held
while waiting for the remote model.

## Response and validation

**Manual advisory policy (December 2 update).** The user requested recommendations even
when indicators are stale. Advisory requests assess a frozen saved snapshot and return
warnings for stale/missing indicators, old/unavailable quotes, feed outages, replay and
changes during inference. They never claim that stale inputs are current. References must
still match that snapshot exactly; unavailable timestamps and SMA values must be explicit
JSON null. Model JSON/actions/symbol/explanation remain validated. A model may recommend
BUY, SELL or HOLD on the available evidence without a fresh crossover.

A valid model recommendation has `status=accepted`, `policy=advisory`,
`recommendation_origin=model` and `trading_eligible=false`. If the model is unavailable,
times out or returns invalid/mismatched content, the application displays **HOLD** as
`recommendation_origin=application_fallback`, `status=rejected`, with the actual reason.
That fallback is an application default, not an invented model answer or executable order.
Uncertain browser errors also display a clearly labeled local HOLD while preserving the
request identity for recovery. A completed failure can be retried with a new ID, without
another image request. No automatic retry is added.

**Strict policy (unchanged for the bot).** The following rules apply to default strict
requests and all automatic-strategy reviews:

Required JSON keys: decision (BUY/SELL/HOLD), symbol, market_timestamp, numeric sma20/sma50,
and nonblank explanation. Optional confidence_description is text, not a probability.
Extra fields, duplicate keys, malformed JSON, code fences, unsupported actions, nonfinite
values, missing fields and overlong explanations are rejected. Symbol and timestamp must
match exactly; indicator values must equal the transmitted numeric values using Decimal
comparison. A recommendation is not required to agree with the SMA direction: this is AI
decision support, not a second implementation of the crossover rule.

Before and after provider invocation, source and receipt age must be within FRESH_SECONDS,
feed must be live or real_time_unverified, and quote provenance must be live/delayed.
Missing prices/SMAs, replay/recorded/simulated input, future clocks, outages and old indicator
windows cause no-action rejection. The last indicator opening may be no older than two
selected intervals plus freshness tolerance. A hash of market/candle/indicator/account/
strategy context is compared again after response; intervening changes reject the response.
Age fields are excluded from identity but rechecked explicitly. This intentionally rejects
many responses on a rapidly changing feed. It does not promise execution-time freshness.

Accepted results contain recommendation and validation status but ALWAYS action=NO_ACTION
and execution_enabled=false. Rejected results have decision=null and a reason; any parsed
response remains audit evidence only. Invalid BUY/SELL never becomes executable HOLD or
an order. Natural-language explanations are untrusted display text rendered with Vue
escaping. Numeric references are verified; arbitrary prose cannot be exhaustively fact-checked.

## Persistence and duplicates

Additive `ai_decisions` table preserves request key/fingerprint, symbol/provider/model,
UTC request timestamp, context hash/JSON, pending/accepted/rejected status, redacted raw
response and result JSON (parsed response, reason, explanation, validation). Indexed by
symbol/id; unique request_key prevents repeated remote calls. Terminal records are immutable
and deletion is prohibited. Existing observation/account tables are not changed or reset.

A request is reserved transactionally before network I/O. Repeated identical keys return
the original result or pending state; using a key for another scope returns409. Uncertain
browser failures retry the same identity. An interrupted process can leave pending evidence;
that key is never automatically reissued, avoiding uncertain duplicate charges. Advisory
request identity includes the policy, while legacy strict fingerprints are preserved; an
ID cannot be reused across policies. Advisory policy, warnings, origin and execution
ineligibility are stored in existing context/result JSON. No schema migration is needed. A deliberate
new request needs a new key (refresh the UI after investigating an interrupted attempt).
Database failures return503 with a safe retry instruction. Raw provider errors and credentials
are never exposed. Exact configured-key and common bearer/key patterns are redacted from
model text; this is not a general personal-data classifier.

## Verification boundaries

Deterministic tests use explicitly synthetic market rows and mocked providers/HTTP transport.
They cover valid decisions, invalid/missing/contradictory fields, stale/missing data, timeouts,
outages, duplicate and concurrent requests, restart/interruption, changed context, secret
redaction, immutable audit records and no orders/account mutations. Frontend tests cover
recommendation/rejection, replay disable, symbol reset and retry identity.

No OpenRouter credential or model was available at initial inspection. No real model request
or native structured-output capability has been successfully verified. Live verification
remains pending local credentials, model selection and eligible fresh market context. No new
browser visual verification or GitHub CI run is claimed for this stage. See the evidence log
for executed test counts, environment and actual revised test expectations.

Final November29 automated results:241backend tests passed (one existing deprecation
warning),61frontend tests passed across15files, production build passed. Tested source
matched83workspace app/test files. See [evidence log](evidence-log.md) and
[evidence directory](evidence/2026-11-29-ai/). npm ci reported4moderate existing dependency
advisories; dependencies were not upgraded as part of this feature.


November29 follow-up: actual browser verification now completed in a separate, visibly
labeled mocked-provider fixture instance. Accepted recommendation, missing-data rejection,
symbol clearing, replay disable and live return were observed. Panel spacing and unavailable
age formatting were corrected and rechecked. This is not live OpenRouter verification.

November29 credential follow-up: local OpenRouter configuration is now present in ignored
backend/.env. Real requests to nvidia/nemotron-3-ultra-550b-a55b:free were attempted twice
with explicitly synthetic test context; completion returned HTTP401 "User not found."
Model-list/auth-key diagnostic GETs returned200. No successful model response or live-market
recommendation is claimed. Sanitized evidence is in docs/evidence/2026-11-29-ai/live-provider-probe.json
(relative to repository root). The tracked env example contains blank key/model placeholders.


November29 — successful retry after user updated local credentials: one real OpenRouter
request to nvidia/nemotron-3-ultra-550b-a55b:free returned HTTP200 and a HOLD response.
The response passed the required structured JSON validation, with matching symbol,
market timestamp and SMA values. Input was an explicitly labeled synthetic fixture;
this verifies provider access and prompt-requested JSON for this request, not live-market
recommendation quality or native JSON-schema support. No orders executed, secrets printed,
commits/pushes or report changes. Latest sanitized result: docs/evidence/2026-11-29-ai/live-provider-probe.json
(path relative to repository root). Previous401 failures remain documented above.


## Separate opt-in execution controller

The decision endpoint still cannot execute an order. The subsequently authorized
[AI agreement bot](ai-trading.md) can consume its validated result only when it matches the
exact confirmed SMA crossover. Context now also includes AI strategy configuration.
Recommendation-only requests never independently trigger orders.


## December 2, 2026 — decision timeout investigation

Three existing decision attempts (IDs 1–3) had terminal `provider_timeout` outcomes. The
configured model was `nvidia/nemotron-3-ultra-550b-a55b:free` through OpenRouter. Its current
catalog described optional reasoning with a high default and support for disabling it.
Local decision reasoning was set to `off`; the configured model and 20-second deadline
were retained. This targets model workload instead of relaxing validation or waiting longer.

A real diagnostic request used previously saved actual workstation context. Tabular candles
reduced the serialized model context from 29,571 to 17,556 characters without dropping candle
values. The same configured model returned complete, valid HOLD JSON in **3.627 seconds**,
with exact market timestamp and SMA references. This establishes a successful provider
response for that diagnostic, not a fresh accepted market recommendation or an automated
trade: the reused context was old, and freshness was not claimed.
[Probe evidence](evidence/2026-12-02-decision-timeout/live-provider-probe.json).

Deterministic verification after the change: **320 backend tests passed** (one existing
Starlette/httpx warning; 29.06s), **122 frontend tests passed across 20 files** (2.80s), and the
production build passed (42 modules; 937ms). Tests used the isolated source copy
`/private/tmp/marketpulse-timeout-20261202` with the locked November 30 dependencies.
Provider congestion can still cause timeouts. Even a fast syntactically valid answer can be
rejected when its saved context becomes stale or changes; those safeguards remain intact.


December2 advisory follow-up: full suites passed344backend/130frontend tests and production
build. Real browser image analysis plus a real configured-model advisory returned accepted
HOLD on stale saved market data, with model origin and no execution approval. See the
[evidence log](evidence-log.md#december-2-2026--manual-advisory-decisions-with-stale-or-missing-indicators)
for mocked failure handling, real result and the revised deployment approach.
