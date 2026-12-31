# APUMIA fact_attestation — Integrator Quickstart

> Not a standard. Fast exact checks, permanent proof.

Deterministic external-fact verification under `https://apumia.space` without LLM guessing, tokens, or client deposits.

- **Free window:** `2027-01-01` through `2027-06-30` (`free_window_2027h1`, `daily_quota = 50` per API key, global cap `500`/day).
- **Permanent verification:** Checking previously issued verdicts and receipts remains free after `2027-06-30`.
- **Outcomes:** `satisfied`, `not_satisfied`, or `needs_review`.

## 1. Request an API Key (Private Chat Only)

1. Open `@LLRadar_Ai_bot` in a direct message and send `/key`.
2. Store the returned `apf_...` token immediately — only its `SHA-256` hash is saved in D1 (`fact_api_keys`), one key per Telegram account (`user_sha256`).

## 2. Register a Condition (`POST /api/fact-condition`)

Send `Authorization: Bearer apf_...` with JSON fields: `idempotency_key`, `rule_sha256` (64-hex), `origin_groups` (>= 2 distinct independent groups), `deadline_utc` (int), `grace_period_s` (int >= 0), `max_proof_cost` (int >= 0), and optional `dry_run`.

## 3. Read a Verdict (`GET /api/fact-verdict` or Bot Lookup)

- **HTTP:** `GET https://apumia.space/api/fact-verdict?verdict_id=fv_smoke_20261231` or `?fact_key=...`
- **Telegram:** Send `fv_smoke_20261231` (or inline `@LLRadar_Ai_bot fv_smoke_20261231`); public key lives at `https://apumia.space/.well-known/notary.json#apumia-notary-ed25519-2026-01`.

## 4. Verify Offline (`gate_accept.py`)

Fetch `gate_accept.py`, `fact_quorum.py`, and `GATE_SHA256SUMS` from `https://github.com/apumiaaifund/apumia-verify` and run:

`python3 gate_accept.py <artifact> <anchor_dir> [tsa_certs_dir] [--ledger calc.json] [--space frame.json] [--fact fact.json]`
