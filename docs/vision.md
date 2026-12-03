# Chart-image interpretation

## Configuration and provider

Vision reuses the backend-only OpenRouter credential and HTTP transport, with a separate
`MARKETPULSE_VISION_MODEL` and `MARKETPULSE_VISION_TIMEOUT_SECONDS` (default60, range1–120).
The env example leaves the model blank: text-model capability is never assumed. Configure
these in ignored backend/.env and restart the backend. `OPENROUTER_API_KEY` remains backend
only. Install backend requirements, now including pinned Pillow13.0.0, for image validation.

GET `/api/ai/vision/status` reports the model, configured state, limits and last catalog
capability result. Before an analysis, OpenRouter's model catalog must advertise `image`
input for the selected model; the check is cached for five minutes. This advertised support
is distinct from a successfully completed image request. No fallback to text-only analysis
or to another model occurs. Vision and chat each have a 6,000-token output budget; structured
text decisions retain 1,500. Incomplete provider completions are rejected.

## Actual chart capture

The main MarketChart exposes capture through the renderer's supported
`chart.takeScreenshot(true, false)` method. This captures current zoom/pan and both price
and volume panes, axes, visible SMA lines and marker primitives, without a crosshair.
It does not fit/reset the chart or construct replacement candles. Hidden SMA/marker layers
stay hidden. Empty, collapsed, loading or failed charts cannot be analyzed.

A canvas label strip adds the selected symbol/interval/mode, stored provenance, overlay visibility, source,
feed status and capture timestamp because these HTML labels are outside the chart canvas.
The source screenshot is proportionately scaled only when needed to at most2048wide or
1800high, then the96pixel label strip is added. The preview shows this frozen PNG. Subsequent
live updates do not silently replace the submitted image. Changing symbol/interval/mode
clears the panel and ignores late responses. This control targets the main market chart,
not a separately displayed backtest chart.

## Combined analysis and recommendation workflow

The December 2 dashboard merges the former Chart Analysis and AI Decision Support panels.
One **Analyze Chart** action performs image interpretation, then automatically requests a
separately checked advisory BUY/SELL/HOLD recommendation. The same existing backend endpoints are
used sequentially; no new backend trading path or model capability is assumed.

The vision request still contains only image bytes and chart metadata. The following text
decision request separately sends saved market/indicator and simulated account information
to the configured text model. The UI discloses both transmissions and shows both providers.
Vision prose is not sent as trusted decision context. A screenshot is frozen at capture;
the decision reads a new backend snapshot after analysis and displays its own timestamp.

Only a completed, nonempty interpretation starts the second stage. Vision errors preserve
the image/error state without requesting a decision. A provider or reference-validation failure preserves the
interpretation and shows a clearly application-generated HOLD. Stale/missing saved inputs
are disclosed, rather than blocking manual advice. Uncertain/pending retries reuse the
same decision identity; a completed failure retries with a new identity. Neither repeats
the image request. Replay advice uses labeled saved backend state, not the playback cursor;
unmatched recorded/simulated captures remain interpretation-only. Selection changes and unmounting abort/invalidate both stages.
Neither result executes orders or changes the independently enabled AI bot.

[TradingView screenshot API](https://tradingview.github.io/lightweight-charts/docs/api/interfaces/IChartApi)
and [OpenRouter image input documentation](https://openrouter.ai/docs/guides/overview/multimodal/image-understanding).
The implemented and probed transport uses the existing chat/completions API with a user
content array containing a text metadata part and an actual base64 `image_url` part.

## API, validation and limits

POST `/api/ai/vision` accepts JSON `image` (PNG/JPEG base64 data URL) and `metadata`:
`symbol`, `interval`, `mode`, `source`, `feed_status`, `data_age_seconds`, `captured_at`,
optional paired `range_start`/`range_end`, and bounded `labels`. Symbol/interval use existing
allowlists. Mode is live/replay/recorded/simulated; timestamps must be timezone-aware,
range bounds ordered, and age finite/nonnegative or unavailable. Metadata is explicitly
client-supplied description, not verified backend observations.

Request bodies are capped at3MiB before JSON parsing, including chunked input. Decoded
images are capped at2MiB, dimensions64–4096each, and at most8million pixels. Pillow verifies
format matches bytes, rejects corruption/animation and fully decodes the image. The image
is re-encoded as PNG to strip metadata/trailing content; pixels are retained. Only local
image bytes are accepted, never remote URLs or SVG. Sanitized output also has a2MiB cap.

The local process allows one analysis at a time and at most six attempts per minute.
Oversize returns413, invalid input422, wrong media type415, request throttling429. Provider
errors return a failed result with no interpretation. Response includes model/provider,
metadata and image SHA256/dimensions/byte count; it never returns credentials. The capability
lookup and model request each have the configured timeout. The UI allows time for both.
Limits are process-local; public/multi-user deployments would need authentication and a
shared quota. This remains a local single-user workstation.

## Interpretation and separation

The model receives the actual image plus limited labels/range/provenance/age, not structured
OHLC data, account balances, trade history or chat messages. Prompts ask for visible movement,
apparent trend, SMA relationships, crossover arrows, volume if visible, and uncertainty.
They prohibit inventing unreadable exact values, trading instructions and guarantees.
Image text/metadata are untrusted data, never tool instructions. Responses are plain text,
rendered by Vue as text rather than HTML. No model tools, order calls or database/account
writes exist in the vision service. The structured decision API and agreement bot remain
separate. Images/analyses are not persisted by the application; previews remain in browser
memory until cleared, and provider retention is governed by the provider's policies.

Visual interpretation is not a mathematical SMA verification, execution recommendation or
forecast. Small labels may be illegible; scaling may reduce detail; models may hallucinate.
Metadata and image can be inconsistent in manually crafted API requests. Capability checks
do not guarantee availability or accurate visual interpretation. No live audio was added.

## Verification

Seventeen deterministic backend tests cover image bytes in the model request, PNG/JPEG,
missing/invalid/oversized/unsupported images, dimensions, metadata/API validation, provider
failures, text-only rejection, request limits, independent output budget and no trading
side effects. Four new frontend tests cover canvas capture/panes/markers/current range,
labels, preview, exact image submission, selection reset and capture failure.

Full regression:291backend tests passed (one existing Starlette/httpx deprecation warning),
70frontend tests passed, production build passed. Tests ran in the source-matched isolated
copy with locked dependencies. Evidence: [logs and captured image](evidence/2026-11-29-vision/).
The browser fixture used actual MarketChart/VisionPanel components and the actual chart
library. All its candles, indicator lines, marker and reliable volume values were explicitly
synthetic visual fixtures, not a strategy calculation reference or live market observations.
The visible fixture banner and transmitted image identify that provenance.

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

## Integrated verification — November 30, 2026

The complete dashboard's actual chart screenshot was sent to
`nvidia/nemotron-3.5-super-vl:free`, with an actual image content part. The retained PNG is
60,474 bytes, SHA256 `7289da8260743f0a01fc998cda1929e073e4df38d553c4cadd2f98d28716a597`.
The model returned an interpretation visible in the panel. This was real inference on
explicitly synthetic chart candles/volume; no real-market prediction or trade is claimed.

The first screenshot inherited LIVE from the workspace selector despite synthetic candle
provenance. The capture and returned interpretation exposed that error. Capture now derives
SIMULATED/RECORDED from candle provenance, preserves REPLAY when selected, and includes the
stored modes in the label strip. Five capture regression cases and a second real-model
request verified the correction. Pre-fix image/response evidence remains preserved.
The first model answer also misread a timestamp; visual accuracy is not guaranteed by
successful image transmission and is never an execution input.

[Current image](evidence/2026-11-30-final/browser-chart.png),
[transmission metadata](evidence/2026-11-30-final/vision-transmission.json),
[interpretation](evidence/2026-11-30-final/vision-answer.txt),
[full review and current test results](part-4.3-review.md).
