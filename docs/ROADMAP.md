# Product roadmap

| ID | Capability | v0.1 | Next release / production |
|---|---|---|---|
| FR-01 | Excel, CSV, JSON upload | Implemented (first sheet, two files) | Multi-sheet and source adapters |
| FR-02 | Mapping suggestion | Header heuristic; editable | Evidence-based semantic mapping with approval |
| FR-03 | Keys and comparison rules | Single join key, paired fields, case sensitivity, tolerance | Composite keys, filters, transformations, reusable templates |
| FR-04 | Missing/duplicate/inconsistent data | Implemented | Domain-specific rules and fuzzy suggestions |
| FR-05 | AI investigation | Optional read-only tools over selected evidence | Source connectors and retrieval from approved runbooks |
| FR-06 | Evidence-backed action | Structured recommendation, evidence IDs, uncertainty | Semantic grounding tests, live model evaluations |
| FR-07 | Reporting | CSV, dashboard | XLSX, charts, scheduled delivery |
| FR-08 | Human approval | Approve/reject with note, no source write | Authenticated reviewer identity, separate duties, authorized remediation |
| FR-09 | Scheduling | Not implemented | Durable scheduler and idempotent run jobs |
| FR-10 | History and audit | Database, event records, run deletion | Tamper-resistant audit, retention, immutable source hashes |

## Proposed MVP increments

1. Customer interviews and domain templates: finance, timesheet, migration validation.
2. File-source connectors, persisted mapping presets, background processing, recurring reconciliation.
3. Authorized read-only evidence connectors, optional RAG for runbooks, benchmark live model correctness and latency.
4. OIDC, RBAC, tenant-aware architecture, encryption, audit retention, security and load tests.
5. Paid pilot, measurable time saved, support process and deployment packaging.

## Evaluation hypotheses

Test accuracy on labeled records, exception classification precision/recall, evidence citation accuracy, recommendation correctness (human-reviewed), tool policy compliance, median/p95 latency and cost per investigation. Compare manual effort before and after an actual pilot. Do not extrapolate synthetic benchmark results to business ROI.
