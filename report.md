# MarketPulse — Assignment 4, Part 4.3

## Repository information

Project: MarketPulse — Live Market Workstation
* Repository: [FetrowSchool/Marketpulse](https://github.com/FetrowSchool/Marketpulse)
* Submitted Commit: [ae3f7422dfd63587040945438f9ef65aaeda4275](https://github.com/FetrowSchool/Marketpulse/commit/ae3f7422dfd63587040945438f9ef65aaeda4275)


## Configuration

The app uses a Vue frontend, FastAPI backend, and SQLite database running locally. OpenRouter provides the text-based AI models used for market decisions and chatbot functionality, while OpenAI provides the audio integration. For startup instructions, database initialization, and configuration details, refer to the project’s README.

For part 2, I exapnded the app by adding technical indicators, simulated trading, and historical backtesting. The app still uses ue 3, FastAPI, and SQLite while building on the market-data dashboard developed in Part 4.1. The goal of this part was to allow the application to interpret market trends, generate trading signals, and evaluate the results of a trading strategy.

## Implementation

1. AI Decision Support

Implemented an AI decision feature that provides BUY, SELL, or HOLD recommendations. The backend supplies the model with, saved market prices and completed candles, short and long SMA values, market feed status and data freshness, simulated account balances and positions. Responses are validated before being displayed. The decision support panel provides an explanation alongside all recommendations.


2. Decision Audit Trail

Added SQLite persistence for AI trading decisions and their validation results.

The audit trail records:
* AI decision attempts.
* Model recommendations and explanations.
* Validation results.
* Agreement or disagreement with the SMA strategy.
* Links to resulting simulated orders and fills.

Persistent identifiers help prevent duplicate execution following reconnections or restarts. This makes it possible to review why a trade occurred or why the system decided not to trade.

3. Workstation Chatbot

Implemented a chatbot that retrieves information from the existing workstation.

Its available context includes:
* Market information and saved observations.
* SMA indicators and strategy decisions.
* Simulated account balances and positions.
* Trade history.
* Backtesting summaries.

Conversations are saved, and the interface displays retrieved context so users can understand what information supports an answer.

4. Chart-Image Interpretation

Added an Analyze Chart feature that captures the displayed chart and sends the actual image to a vision-capable AI model. The model interprets visible market patterns, SMA relationships, crossover markers, and trading volume. The app displays the captured image alongside the model’s interpretation. 

5. Live Voice

Implemented real-time voice interaction using OpenAI’s native audio capabilities through WebRTC.

The feature supports:
* Microphone input.
* Real-time spoken responses.
* Live conversational interaction.
* Session limits and cleanup.
* Read-only workstation context.

Permanent API credentials remain on the backend. Voice interactions cannot execute trades.

## MVC

The app has separate responsibilities across its frontend, backend, and database.

Model: FastAPI services handle market information, SMA calculations, AI requests, response validation, simulated trading, and database operations.

View: The Vue frontend displays AI recommendations, automated trading status, audit history, chatbot conversations, chart interpretations, and voice controls.

Controller: Backend API endpoints coordinate requests between the frontend, AI providers, trading services, and SQLite persistence.

## AI Disclosure and Evidence Log

AI tools were used throughout development to assist with implementation, debugging, testing, and documentation. The project includes AI-USE.md, which documents the coding agents, editors, and models used during development.

One revised approach involved increasing the chatbot’s response window after seeing that longer responses could be cut off. The response window was adjusted without changing the limits used for trading decisions.

Other corrections included improving screenshot labels for simulated and recorded data and clearing backtest errors when switching between symbols.

## Limitations

Part 4.3 completes the AI-assisted interaction portion of the MarketPulse workstation. The app now combines market data, SMA-based indicators, simulated trading, backtesting, AI decision support, automated trading safeguards, conversational assistance, chart-image interpretation, and live voice interaction.

Several limitations remain:
* Market-data availability depends on market hours.
* AI recommendations depend on model availability and the quality of available market observations.
* Historical backtesting does not guarantee future performance.

## Project Files and Documentation

- [README.md](README.md)
- [AGENTS.md](AGENTS.md)
- [design.md](design.md)
- [Architecture Documentation](docs/architecture.md)
- [Database Documentation](docs/database.md)
- [SMA and Crossover Rules](docs/indicators.md)
- [Simulated Accounting and Execution Assumptions](docs/paper-trading.md)
- [Automatic SMA Strategy](docs/strategy.md)
- [Backtesting and Limitations](docs/backtesting.md)
- [Latest Verification Record — November 16](docs/testing-2026-11-16.md)
- [Browser Test Cases](docs/browser-test-cases.md)
- [AI Use Disclosure](AI-USE.md)
- [Evidence Log](docs/evidence-log.md)

### Verification evidence

- **Latest automated checks (December 2, 2026; isolated source copy):** 344 backend tests passed with one Starlette/httpx deprecation warning; 130 frontend tests passed; the Vite production build succeeded. SHA-256 comparison found all 122 tested source/configuration files matched the workspace at verification time. See [backend output](docs/evidence/2026-12-02-advisory/backend-tests.txt), [frontend output](docs/evidence/2026-12-02-advisory/frontend-tests.txt), [production build output](docs/evidence/2026-12-02-advisory/frontend-build.txt), and [source hash comparison](docs/evidence/2026-12-02-advisory/source-hashes.json).
- **Mocked browser workflow:** advisory fallback, timeout, and decision-only retry were exercised using actual saved Yahoo observations with mocked vision and decision responses. The temporary account remained at $10,000 with no orders, fills, or positions. See [browser verification summary](docs/evidence/2026-12-02-advisory/browser-verification.json), [request trace](docs/evidence/2026-12-02-advisory/browser-request-trace.json), [fallback screenshot](docs/evidence/2026-12-02-advisory/browser-fallback.jpg), and [stale-data advisory screenshot](docs/evidence/2026-12-02-advisory/browser-stale-advice.jpg).
- **Real-provider browser observation:** a captured chart image was sent to OpenRouter vision and a subsequent advisory request returned an accepted model HOLD for saved AAPL data. The recorded result carries stale/delayed and feed-unavailable warnings; it was advisory only, not eligible for trading, and did not execute an order. See [real browser result](docs/evidence/2026-12-02-advisory/live-browser-result.json) and [browser screenshot](docs/evidence/2026-12-02-advisory/live-browser-advice.jpg).
- **Earlier Part 4.2 reference checks:** [November 16 test summary](docs/evidence/2026-11-16/summary.json), [SMA reference values](docs/evidence/2026-11-16/sma-reference.json), [browser workflow results](docs/evidence/2026-11-16/browser-checks.json), [crossover and simulated fill screenshot](docs/evidence/2026-11-16/browser-chart-crossover.jpg), and [backtest results and equity curve](docs/evidence/2026-11-16/browser-backtest-panel.jpg).
- **CI scope:** the local GitHub Actions workflow is configured, but no hosted GitHub Actions run for the uncommitted Part 4.3 changes is evidenced here. The last documented hosted run applies to the earlier committed Part 4.2 version.

## Demonstration Recording

Link: https://drive.google.com/file/d/1iWFVoMkykX7rrght4w5eaGj-XIMnlO5T/view?usp=sharing
