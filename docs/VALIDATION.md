# Validation record — v0.1.0

## Executed in the creation environment

- Python 3.13.5 / Linux: `python -m pytest -q` from `backend` → **22 passed**.
- Coverage includes golden invoice dataset, numeric tolerance and precision, malformed CSV, XLSX/JSON ingestion, case-insensitive duplicate and missing-key handling, REST integration, persistence, approval transitions, audit and CSV injection protection, local HTTP mutation boundary, and simulated AI tool calls, citation validation, unauthorized tool refusal and provider error fallback.
- Synthetic engine benchmark: 10,000 rows on each side; 9,900 matches, 100 exceptions, 99% group match rate; **0.0545 seconds** for deterministic reconciliation only in one run. See `benchmark-result.json`. This excludes upload, parse, persistence, network, UI and model latency and is not a production performance claim.
- JSX syntax transpilation: passed with TypeScript's JSX transpiler. This is not a Vite bundle build or browser test.

## Not executed / local verification required

- `npm install`, Vite build and browser end-to-end: npm registry DNS was unavailable. No npm lockfile could be generated. Run the commands in README and verify all UI interactions.
- Live model provider: no API credentials used. Model tool calls were simulated using HTTPX MockTransport. Enable a compatible model and evaluate actual recommendations before claiming live AI success.
- PostgreSQL: SQLAlchemy configuration and Compose definition included, but no Docker or PostgreSQL runtime available for testing. SQLite was tested.
- Scheduling, email, source connectors, SSO/RBAC, multi-tenancy, RAG, MCP and production deployment are intentionally outside this release.

## Manual acceptance checks

| Test | Expected |
|---|---|
| Open UI and check health | SQLite; Rules-only ready |
| Inspect sample files | 9 and 7 source rows; Invoice ID / invoice_id suggestion |
| Amount Number with 0.01 tolerance | 9 groups; 2 matched; 7 exceptions |
| Open INV-002 | Amount difference of 50, evidence on both sides |
| Open INV-004 | Duplicate group, 2 left / 1 right; no arbitrary matching |
| Open INV-005 | Invalid numeric field |
| Rules investigation | Labeled rules, action and uncertainty |
| Approve without note | Blocked |
| Approve with note | Persisted decision; audit event; source files unchanged |
| Reload / reopen run | Persisted findings and review |
| Export CSV | Includes all 9 result groups and review details |
| Optional real AI | Consent, `ai` mode, real tool trace, valid citations; failures labeled fallback |
| Optional PostgreSQL | Health reports postgresql; repeat sample flow |
| Delete run | Run and associated data removed |
