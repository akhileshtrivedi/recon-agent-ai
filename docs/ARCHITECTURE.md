# Solution architecture — ReconAgent AI v0.1.0

## 1. Business context and scope
Operations analysts compare extracts, investigate exceptions and record decisions. The application supports two uploaded datasets, one join key per file and up to twelve paired comparison fields. It preserves original source files, uses only synthetic/authorized data, and records human review without executing a source-system change. Scheduled reconciliation, ERP/SharePoint adapters, SSO, tenant isolation and deployment hardening are future scope.

## 2. System context and HLD
```mermaid
flowchart TB
    Analyst[Operations analyst / reviewer] --> UI[React SPA]
    A[Source A CSV XLSX JSON] --> UI
    B[Source B CSV XLSX JSON] --> UI
    UI -->|REST / multipart| API[FastAPI boundary]
    API --> Parser[Ingestion and mapping suggestion]
    API --> Match[Deterministic reconciliation engine]
    Match --> DB[(SQLite or PostgreSQL)]
    API --> Agent[Bounded investigation orchestrator]
    Agent --> Tools[Allowlisted read-only evidence tools]
    Tools --> DB
    Agent -->|Explicit consent / selected evidence| LLM[Configured compatible model API]
    Agent --> DB
    API --> Review[Human review and report service]
    Review --> DB
    Review -->|CSV report| UI
```
The tool handlers in v0.1.0 receive a snapshot of the selected finding and mapping already read from the database; they do not run arbitrary database queries. The arrows depict logical data access rather than separate deployable services.

## 3. Component responsibilities (LLD)
| Module | Responsibility |
|---|---|
| `ingestion.py` | Validate file limits, parse flat tabular values, suggest normalized header pairs. |
| `schemas.py` | Strict mapping, review, AI recommendation contracts. |
| `reconciliation.py` | Hash-based full outer grouping, duplicate handling, Decimal comparison, summary. |
| `agent.py` | Rules-only investigation, provider adapter, tool allowlist, bounded loop and evidence ID validation. |
| `db.py` | SQLAlchemy entities, database configuration and sessions. |
| `main.py` | REST routes, database transactions, optimistic versions, audit, CSV safety and local boundaries. |
| `frontend/src/main.jsx` | Source preview, editable mapping, findings table, investigation/review, export/history. |

## 4. Data flow and rules
```mermaid
flowchart LR
    F[Two uploads] --> P[Validate and parse]
    P --> M[Analyst confirms mapping]
    M --> N[Normalize keys / index rows]
    N --> C[Compare one-to-one groups]
    C --> G{Exception?}
    G -->|No| S[Matched]
    G -->|Yes| E[Exception with selected evidence]
    S --> DB[(Run / findings)]
    E --> DB
    DB --> I[Investigation]
    I --> H[Human review]
    H --> R[Audit / CSV report]
```
Group classification precedence: blank key individually; duplicate key on either side; missing side; invalid numeric field; value mismatch; otherwise matched. Keys and text trim whitespace and optionally casefold. Numeric comparisons use finite Decimal values and absolute tolerance. Empty numeric fields are invalid. Text blanks compare equal. IDs that have already lost leading zeros in numeric Excel cells cannot be recovered. JSON is a flat array of same-field objects. Only the first XLSX sheet is read; formula values are cached values, not evaluated. Rows in a duplicate group are not arbitrarily paired. Match rate = matched groups / all groups. Input row totals are conserved.

## 5. Investigation sequence
```mermaid
sequenceDiagram
    actor Analyst
    participant API
    participant DB
    participant Agent
    participant Model
    Analyst->>API: POST investigate (mode, consent)
    API->>DB: Load finding and mapping
    API->>Agent: Immutable selected evidence
    alt Rules mode
        Agent->>Agent: Explain deterministic status
    else AI enabled and consent granted
        Agent->>Model: System prompt + tool schemas
        loop At most 4 tool calls / 5 requests
            Model-->>Agent: Requested tool
            Agent->>Agent: Validate allowlist and empty arguments
            Agent->>Model: Bounded evidence payload
        end
        Model-->>Agent: Structured recommendation
        Agent->>Agent: Validate schema and returned evidence IDs
        Note over Agent: Failure => explicitly labeled rules fallback
    end
    Agent-->>API: Recommendation and trace
    API->>DB: Save if version unchanged + audit
    Analyst->>API: Approve/reject + note
    API->>DB: Conditional review update + audit
```
Agent has no mutation tool, shell, open URL, email or arbitrary query capability. It decides which of three allowed read-only tools to call, based on returned evidence. It may suggest hypotheses but is instructed to identify uncertainty. The app checks structural validity and evidence IDs, not semantic truth. Human review is the decision authority.

## 6. Data architecture
```mermaid
erDiagram
    RUNS ||--o{ FINDINGS : contains
    RUNS ||--o{ AUDIT_EVENTS : records
    RUNS {
        string id PK
        datetime created_at
        string left_name
        string right_name
        json mapping
        json summary
    }
    FINDINGS {
        int id PK
        string run_id FK
        text key
        string status
        json evidence
        json investigation
        string review
        text review_note
        int version
    }
    AUDIT_EVENTS {
        int id PK
        string run_id FK
        int finding_id
        string event
        json detail
        datetime created_at
    }
```
The run is the transaction boundary. Findings include the first five selected rows on each side, row counts and deterministic differences. Full input files are not retained. Mapped evidence and review notes are persisted. Audit events are mutable by database administrators; they are not a tamper-proof regulatory ledger. Deleting a run cascades to findings and events.

## 7. Security and deployment
```mermaid
flowchart LR
    Browser[Local browser] -->|127.0.0.1:5173| Vite[Vite dev server]
    Vite -->|/api proxy, loopback| FastAPI[FastAPI :8000]
    FastAPI --> SQLite[(Local SQLite file)]
    FastAPI -. optional .-> PG[(PostgreSQL :5432)]
    FastAPI -. opt-in HTTPS .-> Provider[LLM provider]
```
Use localhost only, not public or shared networks. No identity service, multi-tenancy or encryption at rest is implemented. Basic trusted-host and Origin checks restrict typical cross-origin writes, not malicious local processes. Payload and workbook expansion limits are application-level safeguards; deploy request limits at a reverse proxy for production. Never use proprietary data, credentials, financial PII or regulated data in the demo. CSV formula-looking values are prefixed with an apostrophe. The configured model endpoint is operator-controlled; hosted calls may incur charges and provider retention. For production implement OIDC, scoped RBAC/ABAC, tenant boundaries, encrypted storage, egress allowlist, robust request limits, privacy review, secrets manager, immutable audit, retention policy and durable workers.

## 8. API integration
FastAPI publishes `/docs` and `/openapi.json`. `/api/preview`, `/api/runs`, `/api/runs/{id}/findings`, `.../{finding_id}/investigate`, `.../{finding_id}/review`, `/audit`, `/report.csv`, and DELETE `/api/runs/{id}` are the principal endpoints. Pagination uses offset and limit. CSV export includes all findings, classification and review status. Integration is HTTP synchronous, with a maximum of five provider requests per investigation. For production move model calls to a durable queue, make jobs idempotent, use rate and cost limits, and implement schema migrations and monitoring.

## 9. NFR and trade-offs
- Performance: index rows by key in linear expected time, compare only one-to-one groups. Max 10,000 rows per file, 80 columns, 5 MB, 12 comparisons. Memory and storage depend on input volume; benchmark only measures the engine.
- Availability: local single process; no SLA, HA or disaster recovery claim.
- Reliability: atomic run creation, optimistic review/investigation updates, bounded external calls, rules fallback. No live retries intentionally to limit cost.
- AI quality: simulated tool-call tests and golden deterministic fixtures included. Real-model evaluation is required before claims about AI quality.
- Observability: tool trace, investigation mode and audit events; no full model traces, token accounting or external telemetry yet.

## 10. ADR summary
| ADR | Decision | Rationale / consequence |
|---|---|---|
| 001 | Modular monolith | Fast setup, minimal deployment cost; split services only when needed. |
| 002 | Deterministic engine first | Reproducible reconciliation; never let AI calculate authoritative matching. |
| 003 | Bounded custom tool loop | No orchestration framework dependency for three tools; LangGraph is an option for durable complex workflows later. |
| 004 | SQLAlchemy / SQLite default, optional PostgreSQL | No Docker prerequisite; optional enterprise-oriented relational storage. |
| 005 | Explicit approval only | Audit decision, no source mutations; requires manual correction. |
| 006 | Provider adapter | OpenAI-compatible Chat Completions protocol; model must support function calling and JSON content. No specific provider assumed. |
| 007 | No RAG/vector DB, MCP or multi-agent initially | Evidence is structured, three local tools sufficient. Add only for independently justified use cases. |
| 008 | Local-only POC | Avoid exposing unauthenticated endpoints, lower setup friction. |
