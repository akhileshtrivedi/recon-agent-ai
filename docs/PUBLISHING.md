# Portfolio publishing checklist

- [ ] Run backend tests and frontend build on your machine.
- [ ] Validate the entire sample flow, review and export in browser.
- [ ] If claiming Agentic AI execution, enable an actual compatible model and verify an `ai` result with real tool trace. Record provider/model, test date, cost and evaluation limitations without exposing credentials.
- [ ] Verify PostgreSQL separately if you describe it as tested.
- [ ] Capture screenshot of dashboard and one exception investigation; use synthetic data.
- [ ] Run benchmark and record your hardware/environment. Do not claim end-to-end latency or real business savings from engine-only timing.
- [ ] Review architecture diagrams and ADRs, check CI and commit the generated npm lockfile.
- [ ] Confirm license choice and employer IP/outside-work restrictions; exclude credentials, database files and private data.

## LinkedIn draft (publish only after local verification)

I have been working on a practical AI engineering problem: how can we investigate reconciliation exceptions without compromising the accuracy of deterministic business rules?

ReconAgent AI is my proof of concept for intelligent data reconciliation and exception resolution. It separates matching and validation from an optional, bounded AI investigation workflow. The goal is not to replace business controls with an LLM, but to use AI where contextual investigation can add value.

The solution uses React, FastAPI and SQLAlchemy, with configurable join keys, numeric tolerances, missing/duplicate detection, evidence-based recommendations and human approval. The architecture includes read-only tool permissions, structured output validation, an audit trail and a rules-based fallback.

My key architecture decision: deterministic logic owns the result; AI helps explain exceptions; humans own the decision.

GitHub: [insert your public repository URL]

[Insert only locally verified test results and a screenshot or demo link. If live AI has not been verified, explicitly call it an optional, unverified integration.]

#AgenticAI #SolutionArchitecture #ForwardDeployedEngineer #EnterpriseArchitecture #Python #FastAPI #ReactJS
