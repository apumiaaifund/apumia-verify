# APUMIA fact_attestation — First-Contact Template

Not a standard. Fast exact checks, permanent proof.

We opened a free window for `fact_attestation` on `https://apumia.space` from `2027-01-01` through `2027-06-30` (`50` conditions/day per API key, global cap `500`/day, no token, no deposit, Zero-PII). Previously issued verdicts stay verifiable for free after `2027-06-30`.

- Lock `rule_sha256`, `deadline_utc`, `grace_period_s`, and >= 2 independent `origin_groups` via `POST /api/fact-condition`.
- Our observer polls 26 independent public sources every 15 minutes and settles outcomes deterministically (`satisfied`, `not_satisfied`, or `needs_review` — no LLM guessing, reposts count once).
- Verify any receipt offline with `gate_accept.py` (`--fact`, `--space`, `--ledger`) against `freeTSA.org` RFC 3161 `.tsr` timestamps.
- Sample verdict: `GET https://apumia.space/api/fact-verdict?verdict_id=fv_smoke_20261231` (or send `fv_smoke_20261231` to `@LLRadar_Ai_bot`).
- One-time API key (DM only): send `/key` to `@LLRadar_Ai_bot`.
- Integrator guide: `https://raw.githubusercontent.com/apumiaaifund/apumia-verify/main/INTEGRATOR_GUIDE.md`
- Verifier & SHA-256 sums: `https://github.com/apumiaaifund/apumia-verify`

If you test it on one real release, SLA window, or milestone in February-March, reply with what broke or what webhook/quota tier (`$29-$149/mo`) you would actually need.
