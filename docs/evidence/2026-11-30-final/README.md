# November 30 integrated audit artifacts

The [review](../../part-4.3-review.md) explains evidence categories and outstanding work.
Logs are actual command output; screenshots came from the complete application through
CUA. JSON traces distinguish real Yahoo receipts, recorded reprocessing, mocked models
and simulated ledger activity. No credential values or audio recordings are included.

The test source copy was `/private/tmp/marketpulse-final-20261130`, with freshly installed
locked dependencies. `source-hashes.json` compares runtime source/configuration/tests to
the workspace. `baseline.json` and `security.json` retain HEAD/report identity and scan
scope. The `.env.example` explanatory comment was synced after tests; runtime source was
unchanged. The documentation itself was finalized after testing.

`audit_browser.py` and `audit_trace.py` are copies of disposable audit scripts, retained
as implementation evidence rather than application modules. They were run from the root
of that isolated source copy. Their paths are machine-specific, and `audit_browser.py`
reads already-authorized credentials from the workspace's ignored backend/.env into
memory. Do not run them against the user's account/database or treat their synthetic MSFT
prices as provider observations. They require the isolated source layout and corresponding
audit artifacts; they are not standalone installation scripts.

The app on ports 5177/8004 used a separate audit HTML/Vite entry with a visible synthetic
data banner and the real `src/main.js`. That entry was not added to the production build.
Provider image observation code wrote only image bytes, metadata and returned text.
`before-provenance-fix-*` artifacts intentionally preserve the incorrect first label and
model interpretation; they are superseded by the corrected image/transmission/answer.

`github-runs.json` records actual remote results for committed Part 4.2, not current local
Part 4.3. `committed-checkout-startup.json` covers that clean committed checkout; the
separate `fresh-start.json` covers current uncommitted source with fresh dependencies.
The previous actual voice evidence remains in the November 29 directories. No new audio
session, submission report, video or Git commit was created during this audit.
