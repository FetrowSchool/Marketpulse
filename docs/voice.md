# Native Live Voice

## Provider and setup

The voice path uses OpenAI Realtime with default `gpt-realtime-2.1` and voice `marin`.
It is native audio-in/audio-out over WebRTC, not a transcription/text-chat/synthesis pipeline.
OpenRouter remains the independent text/vision provider. The OpenAI credential supplied by
the user is read from ignored backend/.env or the process environment; it is never printed,
returned to the browser, or embedded in source. No new credential was created by the agent.

Environment settings:

| Variable | Default / purpose |
| --- | --- |
| OPENAI_API_KEY | Required backend-only OpenAI key |
| MARKETPULSE_AUDIO_PROVIDER | openai |
| MARKETPULSE_AUDIO_MODEL | gpt-realtime-2.1 |
| MARKETPULSE_AUDIO_VOICE | marin |
| MARKETPULSE_AUDIO_SESSION_SECONDS |300; accepted30–600 |
| MARKETPULSE_AUDIO_TIMEOUT_SECONDS |20; accepted1–60 |

Model configuration accepts the documented realtime model family listed in Settings,
not text-only or transcription-only models. Availability still depends on account access.
Restart the backend after changing local configuration. No new audio dependency is required.
Microphone access needs localhost or HTTPS and explicit browser/device permission.
If no permission prompt appears, the panel stops waiting after20seconds and shows a
retry message. Open the app in a regular browser and check that site's microphone
permission; the embedded Codex browser did not show a prompt during this verification.
An unavailable media API also produces an explicit error. Any microphone stream granted
after cancellation or timeout is stopped immediately, without creating a provider session.

## Signaling and credentials

The browser requests a real microphone track, adds it to RTCPeerConnection, creates the
`oai-events` data channel and submits its SDP offer to POST `/api/voice/sessions`. The backend
uses OpenAI's documented unified flow: multipart SDP plus session configuration to
`POST https://api.openai.com/v1/realtime/calls`. The response SDP returns to the browser;
media travels directly between browser and provider. Backend retains the call identifier
from the Location header for the documented `/v1/realtime/calls/{call_id}/hangup` endpoint.

This flow needs **no provider credential in the browser**, including no long-lived key or
provider ephemeral token. The local opaque session ID is a short-lived capability for
context/heartbeat/end only, valid during the configured session lifetime. It is not stored
in browser localStorage and does not authorize another provider call. A backend request key
is used once; uncertain creation is not silently replayed. GET `/api/voice/config` exposes
only safe configuration and readiness, not credential contents.

[Official unified WebRTC flow](https://developers.openai.com/api/docs/guides/realtime-webrtc),
[call creation](https://developers.openai.com/api/reference/resources/realtime/subresources/calls/methods/create),
[hangup](https://developers.openai.com/api/reference/resources/realtime/subresources/calls/methods/hangup),
and [model audio capabilities](https://developers.openai.com/api/docs/models/gpt-realtime-2.1).

## Context and read-only behavior

Session instructions include a bounded actual saved workstation snapshot. The sole function
`get_workstation_context` accepts an empty object. The browser forwards it to POST
`/api/voice/context`; backend validates tool name/arguments and active session capability,
then uses the stored symbol/interval/mode. No symbol or SQL supplied by the model is accepted.
The browser returns the tool output through the Realtime data channel. Duplicate call IDs
are ignored; at most100context reads are allowed per session. There are no order, strategy
configuration or account-write tools, and voice cannot enter either automatic trading path.

Context reuses chat's SQLite snapshot: selected quote, timestamps, ages, feed state, SMA
values and crossovers; five recent observations/completed candles/decision summaries; current
simulated cash/equity/P&L/positions; five recent account orders/fills and latest backtest
summary. Account/trade/latest-backtest data are workstation-wide and labeled accordingly.
Raw arbitrary provider payloads, credentials and chat histories are excluded. The model is
instructed to refresh before questions about current facts, explain missing/stale records,
and never claim simulated or historical returns guarantee future returns. Natural-language
accuracy and compliance are not mathematically guaranteed; actual context is visible.
Replay view retrieves saved database/current account, not a historical replay-cursor account.

## Interface and lifecycle

Live Voice is a separate collapsible panel with explicit Start/End, permission status,
connecting/connected/error states, listening/speech/thinking indicators, mute/unmute, elapsed
time and a maximum duration. A returned spoken-response transcript is optional display only;
it is not an intermediate model input pipeline. Audio diagnostics display RTP packet counts,
energy and provider speech events to support verification without recording audio.

Selection changes, page hide, hidden tab, unmount, device loss, failed/disconnected WebRTC,
provider error or blocked playback stop capture and close data/peer connections. A late
microphone permission result after cancellation is immediately stopped. End is idempotent.
There is no automatic microphone reconnection. Collapsing the panel does not end a call;
its header indicates an active conversation.

Backend duration enforcement is independent of the browser timer. Five-second heartbeats
keep the call active;30seconds without one triggers hangup. Only one creating/active/cleanup-
pending session and three starts per minute are permitted. Failed hangup stays cleanup_pending
and blocks another call while the worker retries. Shutdown hangs up known calls; startup
recovers persisted abandoned calls. An in-memory call map supports shutdown if SQLite is
unavailable. Database and provider outages are not falsely reported as confirmed cleanup.

The additive `voice_sessions` table stores lifecycle IDs, selected scope, request fingerprint,
call ID, timestamps, state/reason and read counts, not microphone audio, SDP or transcripts.
Neither audio nor conversation content is recorded by this app; provider policies still apply.
HTTP signaling JSON is capped at100,000bytes, SDP at65,536characters. Video SDP is rejected.
Browser POST origins must match configured local CORS origins. Local endpoints are not a
multi-user authentication system; deploying publicly requires additional access control.

## Verification and limitations — November29,2026

Latest checks: **308backend tests passed**, one existing Starlette/httpx deprecation warning;
**81frontend tests passed**, production build passed. Seventeen new backend tests cover
signaling, input/config validation, missing keys, provider errors, expiry/heartbeat, duplicate
starts, recovery, hangup retry, database-failure cleanup and read-only tools. Eleven new frontend
tests cover media tracks, denied permission, audio playback, mute, failure, expiration,
repeated start/stop, late permission, missing permission response, tool isolation and panel behavior. Tests use mocks,
disposable databases and the source-matched isolated dependency environment.

The actual supplied key returned HTTP200 for the configured model lookup. The first embedded
browser attempt stayed at “Microphone permission: requesting”; the user confirmed no prompt
appeared. A source refresh reset that pending panel. Two later native-browser control
attempts were interrupted by user activity; automation did not open the fixture there.
The user then opened the fixture directly in a regular browser and reported a microphone
prompt. Real provider signaling accepted an audio SDP offer and returned an audio SDP answer;
provider hangup was also confirmed. These records prove signaling and cleanup, not audible
two-way speech. The isolated fixture used a new simulated account with no market observations,
never the user's trading account. [Signaling evidence](evidence/2026-11-29-voice/browser-session.json)
and [cleanup evidence](evidence/2026-11-29-voice/browser-hangup.json).

The user was then asked to allow access, say “How much simulated cash do I have?” and report
whether the session connected and a spoken reply was heard. Their response was **“Connected
and heard a reply.”** This is user-confirmed real-browser voice evidence, alongside backend-
observed real signaling/cleanup. The actual spoken reply, RTP diagnostics and semantic
accuracy were not independently captured; physical mute/unmute behavior was not verified.
The backend-only signaling artifact retains its false media-verification flags because it
cannot observe browser audio. [Separate user verification record](evidence/2026-11-29-voice-permission/user-verification.json).
Model documentation and deterministic tests remain separate from this live-provider check.
[Latest regression logs and source comparison](evidence/2026-11-29-voice-permission/).

Other limits: provider access/quota/network/permissions can fail; expired calls need explicit
restart. A backend crash while SDP creation is in flight may lose the remote call ID before
it is saved; the browser cannot establish that call without its answer. During a total backend
outage, browser cleanup/duration remain the local controls; server hangup requires provider
connectivity and recovery. The implementation targets the existing single-process local app,
not a distributed voice service. No final submission artifacts were prepared.
