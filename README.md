# ReconAgent AI

**Intelligent Data Reconciliation and Exception Resolution | v0.1.0**

ReconAgent AI is a local-first enterprise automation POC. It separates deterministic reconciliation from optional evidence-driven AI investigations. Upload two datasets, configure join and comparison rules, identify exceptions, investigate them and record human decisions. No source records are changed.

## What works in this release

- CSV, first-sheet XLSX and flat JSON ingestion; preview and conservative column suggestions.
- Configurable single-key matching, case sensitivity, text and Decimal numeric comparisons with absolute tolerance.
- Matched records, missing left/right records, duplicate keys, blank keys, mismatches and invalid numeric values.
- Persistent run history, paginated findings, evidence, investigation, human approve/reject, audit events and CSV export.
- Rules-only investigation without credentials. Optional real LLM tool calling via an OpenAI-compatible Chat Completions endpoint; explicit consent per investigation, 3 allowlisted read-only tools, bounded calls, structured recommendations and labeled fallback.
- React + Vite UI; FastAPI/OpenAPI; SQLAlchemy with SQLite by default and optional PostgreSQL.
- Automated backend tests, synthetic golden fixtures, CI workflow and architecture documentation.

**Status:** single-user local POC, not production-ready. AI is disabled by default. Do not deploy publicly, or use confidential or regulated data. A rules recommendation is not an AI-generated result. See [architecture](docs/ARCHITECTURE.md) and [validation](docs/VALIDATION.md).

## 1. Prerequisites

- Windows 11 or Linux/macOS; VS Code recommended.
- Python 3.13 recommended (tested with 3.13.5). Python 3.12 may work but was not tested.
- Node.js 22 LTS (22.16.0 was available during creation) and npm; access to Python/npm registries.
- Docker Desktop is optional, needed only for the optional PostgreSQL configuration.
- An API key/model is **not required** for the default demo.

Extract the archive. Open the `recon-agent-ai` folder using **VS Code → File → Open Folder**. Open two integrated terminals. All commands below assume the project root initially.

## 2. Start the backend (Windows PowerShell)

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

If Python 3.13 is not installed, install it from python.org or choose a supported Python interpreter explicitly. Using the venv's Python executable avoids needing to change PowerShell execution policy. If `.env` already exists, do not overwrite it. Keep the terminal open.

- API health: <http://127.0.0.1:8000/api/health>
- Swagger: <http://127.0.0.1:8000/docs>

For Linux/macOS, use `python3.13 -m venv .venv`, `.venv/bin/python -m pip install -r requirements-dev.txt`, `cp .env.example .env`, then `.venv/bin/python -m pytest -q` and `.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`.

## 3. Start the frontend (second terminal)

```powershell
cd frontend
npm install
npm run build
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` to port 8000, so no browser CORS setup is needed. The app is bound to loopback. After first successful install, commit the generated `package-lock.json` and change CI to `npm ci` for repeatable dependency resolution. The original archive does not contain a lockfile because npm registry access was unavailable during creation.

Alternatively, after dependency installation, use **Terminal → Run Task → ReconAgent: Run both** in VS Code. Stop servers with Ctrl+C.

## 4. Run the sample use case

1. Upload `data/source_a.csv` as LEFT and `data/source_b.csv` as RIGHT.
2. Click **Inspect & suggest mapping**.
3. Confirm `Invoice ID` ↔ `invoice_id` as join keys.
4. Keep Customer, Currency and Status comparisons as Text. Set Amount to **Number**, tolerance **0.01**.
5. Click **Run reconciliation**. Expected:

| Metric | Expected |
|---|---:|
| Left rows | 9 |
| Right rows | 7 |
| Result groups | 9 |
| Matched | 2 |
| Exceptions | 7 |
| Match rate (groups) | 22.22% |
| Value mismatch | 2 |
| Invalid numeric value | 1 |
| Missing left / right | 1 / 1 |
| Duplicate key | 1 |
| Blank key | 1 |

6. Open INV-002, select **Rules investigation**, read evidence and suggested action. Enter a note and approve/reject. Approval records the recommendation decision only; it does not fix the data.
7. View audit trail, download CSV, refresh the page and reopen the run. Delete demo runs when no longer needed.

If the comparison type for Amount is left as Text, results will differ because `1500.00` and `1500.0` are distinct strings. Exact results are defined in `data/expected.json`.

## 5. Enable a real AI model (optional)

Stop the API, edit `backend/.env` and restart it:

```dotenv
AI_ENABLED=true
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=REPLACE_WITH_A_TOOL_CALLING_MODEL_AVAILABLE_IN_YOUR_ACCOUNT
AI_API_KEY=REPLACE_WITH_YOUR_API_KEY
```

Set the model ID from your own provider account. A ChatGPT subscription does not automatically include API credits. The provider endpoint must implement Chat Completions tool calling with JSON final content and `max_tokens`. Some reasoning models require different parameters and may need adapter changes. Another compatible provider or a local compatible server may be used by changing `AI_BASE_URL` (e.g., `http://127.0.0.1:11434/v1` for a compatible locally running server). Local tool support varies by model. Never commit keys; `.env` is ignored.

Reload the UI, open a pending exception, consent to sending its selected evidence and choose **Investigate with AI**. A successful result is labeled `ai` with a model name, evidence IDs and tool trace. A provider error, invalid response or budget violation produces `rules_fallback`. This does not demonstrate successful live AI. At most four tool invocations, five model requests, 800 completion tokens per request and 12,000 characters per tool payload; actual prompt tokens depend on content. Calls may be charged. Do not use real customer records.

## 6. Optional PostgreSQL

Default SQLite works without any external service. To use PostgreSQL, run from project root:

```powershell
docker compose up -d postgres
docker compose ps
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements-postgres.txt
```

Change `.env` to:

```dotenv
DATABASE_URL=postgresql+psycopg://recon:recon_local_only@localhost:5432/recon
```

Restart the backend. Check `/api/health` for `postgresql`. Tables are created at startup. SQLite history does not migrate automatically. The Docker credentials are disposable local demo values, not production secrets. Stop PostgreSQL with `docker compose down` from root. `docker compose down -v` deletes the database volume and all data. PostgreSQL and Docker were not executed in the creation environment; verify locally.

## 7. Project layout

```text
recon-agent-ai/
├── backend/
│   ├── app/            # API, ingestion, reconciliation, AI, persistence
│   ├── tests/          # Unit, integration and mocked LLM tests
│   ├── requirements*.txt
│   └── .env.example
├── frontend/           # React UI, Vite configuration
├── data/               # Synthetic data and expected results
├── docs/               # HLD, LLD, sequence, ERD, ADR, validation, roadmap
├── scripts/            # Synthetic performance benchmark
├── .github/workflows/  # CI
├── .vscode/            # Launch tasks
├── compose.yaml        # Optional PostgreSQL
└── README.md
```

## 8. Test and benchmark

From `backend`, run `python -m pytest -q` using your activated environment or its explicit Python path. From root on Windows:

```powershell
.\backend\.venv\Scripts\python.exe scripts\benchmark.py
```

The benchmark generates 10,000 rows per side, checks 9,900 matches and 100 mismatches, and times the engine only. The sample data are synthetic. Never claim a percentage of manual effort saved or live AI accuracy without a real evaluation. See [validation](docs/VALIDATION.md).

## 9. GitHub and LinkedIn

Before publishing, verify frontend build, local UI, real AI mode (if you want to claim AI execution), optional PostgreSQL, and capture your own screenshots/results. Inspect `git status` and make sure `.env`, database files, customer data, secrets, and private employer information are excluded. This project is independent from employer systems. Check your outside-work and IP obligations. Choose a license deliberately before public distribution; none has been applied on your behalf.

```powershell
git init
git add .
git status
git commit -m "Initial ReconAgent AI local POC"
git branch -M main
# Create an EMPTY repository on GitHub, then substitute the URL below:
git remote add origin https://github.com/YOUR_USERNAME/recon-agent-ai.git
git push -u origin main
```

See [publication checklist and draft](docs/PUBLISHING.md).

## 10. Roadmap

See [product roadmap](docs/ROADMAP.md). MVP priorities include reusable mapping templates, schedule/connector integration, durable jobs, live model evaluation, and security controls. Avoid introducing vector DB, MCP, multi-agent systems or Kubernetes until justified by a demonstrated requirement.
