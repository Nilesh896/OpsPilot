# TransVigil
### Transaction Vigilance & Intelligence Platform

**Intent-driven financial operations | WebIntentOS | SNH'26 — SNH-WD-05**

TransVigil is a financial transaction investigation platform that turns supported natural-language objectives into permission-aware, executable workflows. Instead of merely answering questions in a chat interface, it executes real application actions, verifies state changes, and records an auditable history of each workflow.

**Status:** Functional local hackathon prototype. Public deployment is not currently provided.

## 1. Problem and proposed solution

Financial operations teams must inspect large transaction datasets, investigate risk signals, and manage cases across multiple screens. Repetitive navigation and manual handoffs increase operational effort and make it harder to trace decisions.

TransVigil provides an intent-driven interaction layer over a working financial operations application. Users describe an objective; the system identifies supported actions, constructs a minimal predefined workflow for that objective, validates permissions and dependencies, requests human approval for writes, executes authorized actions, and verifies the results. Unsupported or ambiguous requests are rejected or returned for clarification.

This implements the WebIntentOS concept in a bounded financial investigation domain. The current planner is deterministic and template-based, not an unrestricted LLM agent or a general-purpose workflow optimizer.

## 2. Key capabilities

| Capability | Implementation |
|---|---|
| Transaction overview | Aggregate statistics and transaction-type distribution |
| Transaction explorer | Search, filters, pagination and individual transaction details |
| Explainable investigation | Deterministic risk rules, risk score and triggered-rule explanations |
| Intent understanding | Natural-language parser for supported financial operations |
| Multi-step planning | Ordered actions, explicit dependencies and runtime parameter bindings |
| Permission enforcement | Server-side role and action validation |
| Human approval | Workflow preview and expiring, user-bound, single-use confirmation tokens for intent-driven writes |
| Execution and verification | Allowlisted API handlers and database-backed verification of writes |
| Failure handling | Clarification, denial, fail-stop execution and skipped dependent steps |
| Case management | Persistent investigations and status transitions |
| Audit history | User-scoped workflow and step-level events with a navigable timeline |
| Account management | Admin-controlled user creation, role and activation management |

## 3. Architecture

```mermaid
flowchart TD
    U[Authenticated user] --> UI[React dashboard and Intelligence]
    UI --> API[FastAPI intelligence API]
    API --> AUTH[JWT authentication and role checks]
    AUTH --> PLAN[Intent parser and workflow planner]
    PLAN --> VALID[Action and workflow validators]
    VALID -->|Ambiguous or denied| STOP[Clarification or denial]
    VALID -->|Read-only plan| EXEC[Workflow executor]
    VALID -->|Write-containing plan| APPROVAL[Human approval and confirmation token]
    APPROVAL -->|Approved and revalidated| EXEC
    APPROVAL -->|Cancelled or expired| STOP
    EXEC --> RESOLVE[Runtime parameter resolver]
    RESOLVE --> HANDLERS[Allowlisted application handlers]
    HANDLERS --> RISK[Rule-based risk engine]
    HANDLERS --> DB[(SQLite database)]
    RISK --> HANDLERS
    HANDLERS --> VERIFY[Result verification]
    VERIFY -->|Next step if successful| EXEC
    VERIFY -->|Failure or final result| RESULT[Workflow outcome]
    API --> AUDIT[Audit logger]
    EXEC --> AUDIT
    AUDIT --> DB
    RESULT --> UI
    DB --> HISTORY[User-scoped audit API]
    HISTORY --> UI
```

The existing application handlers also power the conventional dashboard. The intelligence layer does not generate arbitrary SQL or execute unrestricted code.

## 4. Example workflows

Enter these supported objectives in the Intelligence interface:

| Objective | Planned actions | Approval |
|---|---|---|
| Show dashboard | Retrieve dashboard statistics | No |
| Find transfers of at least 2 lakh | Search matching transactions | No |
| Show financial overview and recent investigations | Retrieve overview and investigation history | No |
| Inspect transaction 20 and investigate its risk | Retrieve transaction, then create investigation | Yes |
| Investigate transaction 20 and escalate the case | Create investigation, then escalate the returned case ID | Yes |
| Inspect transaction 20, investigate its risk and escalate the case | Retrieve transaction, investigate, then escalate | Yes |

### Multi-step execution example

```mermaid
sequenceDiagram
    actor User
    participant UI as Intelligence UI
    participant API as Intelligence API
    participant Engine as Workflow engine
    participant DB as SQLite
    User->>UI: Inspect transaction 20, investigate its risk and escalate the case
    UI->>API: Submit objective
    API->>Engine: Plan and validate actions
    Engine-->>UI: Three-step preview and confirmation token
    User->>UI: Approve workflow
    UI->>API: Submit confirmation
    API->>Engine: Consume token and revalidate
    Engine->>DB: Read transaction 20
    Engine->>DB: Create risk investigation
    DB-->>Engine: Generated investigation ID
    Engine->>DB: Verify investigation and update its status
    Engine->>DB: Verify Escalated status and record audit events
    Engine-->>UI: Step outcomes and verification
```

The escalation step uses the actual investigation ID returned by the preceding successful step, not an assumed or hardcoded case ID. The workflow stops when a required step fails; already committed writes are not automatically rolled back. Uncertain write outcomes are surfaced rather than automatically retried.

## 5. Dataset and risk engine

TransVigil uses the **PaySim synthetic mobile-money transaction dataset**.

| Dataset characteristic | Value |
|---|---:|
| Total transactions | 6,362,620 |
| Fraud-labelled transactions | 8,213 |
| Normal-labelled transactions | 6,354,407 |
| Fraud-labelled proportion (rounded) | 0.129% |
| Local SQLite file size at submission preparation | Approximately 771 MiB |

The `step` field represents a simulated hour, not a calendar date. Amounts are presented in dataset units without assuming an INR currency. Fraud labels are evaluation ground truth and are not inputs to the risk-scoring rules.

### Active risk rules

| Condition | Points |
|---|---:|
| Transaction amount at least 200,000 | +30 |
| TRANSFER with amount at least 100,000 | +25 |
| Positive old sender balance, zero new sender balance, and amount at least old balance | +20 |

A sender-balance inconsistency rule is currently disabled. The active rules can contribute up to 75 points. Scores of 0–29 are Low, 30–59 Medium, and 60 or above High. High-risk transactions are recommended for review; other levels are recommended for monitoring.

**Risk is an investigation-priority signal, not a confirmed fraud determination.** No trained ML model is claimed.

## 6. Security and auditability

- JWT authentication with 30-minute access tokens and an environment-provided signing secret.
- Argon2 password hashing through `pwdlib`; no hardcoded administrator credentials in the reviewed authentication files.
- Server-side active-account, role, action and parameter validation.
- Analyst, Manager and Admin roles; Analysts cannot resolve investigations. Managers can resolve cases, and Admins can additionally set Pending status.
- Intent-driven writes require explicit approval. Confirmation tokens are hashed at rest, user-bound, single-use and expire after five minutes.
- Workflow records include request, confirmation, execution and per-step events, with outcome, verification status, safe parameters and a workflow ID.
- Audit endpoints and the Audit History interface are scoped to the authenticated user's own records.
- Audit history is persistent in SQLite but is not cryptographically tamper-proof.

## 7. Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, CSS, Recharts, Lucide React |
| Backend | Python 3.12, FastAPI, Uvicorn |
| Workflow intelligence | Deterministic intent parser, planner, validators and executor |
| Database | SQLite |
| Data processing | Pandas, PaySim |
| Authentication | PyJWT, pwdlib, Argon2 |
| Configuration | python-dotenv, Vite environment variables |
| Version control | Git, GitHub |

The Gemini SDK is retained in the dependency configuration, but current intent parsing and workflow execution do not rely on a live Gemini or other LLM API.

## 8. Repository structure

```text
OpsPilot/
|-- backend/
|   |-- main.py
|   |-- auth.py
|   |-- create_admin.py
|   |-- risk_engine.py
|   |-- intent_engine.py
|   |-- action_validator.py
|   |-- workflow_planner.py
|   |-- workflow_validator.py
|   |-- parameter_resolver.py
|   |-- confirmation_manager.py
|   |-- workflow_executor.py
|   |-- result_verifier.py
|   |-- audit_logger.py
|   |-- intelligence_api.py
|   `-- requirements.txt
|-- frontend/
|   `-- src/
|       |-- App.jsx
|       |-- Login.jsx
|       |-- Intelligence.jsx
|       |-- IntelligenceWorkflow.css
|       |-- AuditHistory.jsx
|       `-- AuditHistory.css
|-- scripts/
|   `-- import_dataset.py
|-- data/                      # Local dataset and database, not tracked
|-- .gitignore
`-- README.md
```

Selected files are shown; the repository also includes evaluation scripts and frontend assets.

## 9. Run locally (Windows PowerShell)

Prerequisites: Git, Python 3.12, Node.js compatible with the project's Vite version, npm, and a local copy of the PaySim dataset. Use separate terminals for backend and frontend.

### A. Clone and install backend dependencies

```powershell
git clone https://github.com/Nilesh896/OpsPilot.git
cd OpsPilot
python -m venv backend\venv
.\backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\venv\Scripts\python.exe -m pip check
```

### B. Configure authentication

From the repository root, create a local `.env` containing a random signing secret. This command creates the file only when it does not already exist:

```powershell
if (-not (Test-Path .env)) {
    .\backend\venv\Scripts\python.exe -c "from pathlib import Path; import secrets; Path('.env').write_text('JWT_SECRET_KEY='+secrets.token_hex(32)+'\n', encoding='utf-8')"
}
```

Keep `.env` private. Optional backend configuration: `ALLOWED_ORIGINS` is a comma-separated list of trusted frontend origins. The default permits the local Vite development URLs.

### C. Prepare the database

The large raw CSV and local SQLite database are intentionally excluded from Git. Obtain the PaySim synthetic mobile-money dataset separately and place the original CSV at this exact path:

```text
data/raw/PS_20174392719_1491204439457_log.csv
```

From the repository root, create the input directory if needed, then run the importer **only in a fresh workspace** after placing the CSV there:

```powershell
New-Item -ItemType Directory -Force data\raw | Out-Null
# Place the PaySim CSV in data\raw before running the next command.
.\backend\venv\Scripts\python.exe scripts\import_dataset.py
```

The importer reads 10 source fields in batches of 50,000 rows, checks for missing values, assigns an SQLite transaction ID and creates indexes on step, type, fraud label and amount. It creates `data/opspilot.db` with the `transactions` table. The expected full-dataset counts are 6,362,620 transactions, 8,213 fraud-labelled and 6,354,407 normal-labelled records.

**Warning:** The importer drops and recreates the `transactions` table. Do not run it against an existing demonstration database. A re-import can invalidate transaction references in existing investigations and audit records; preserve the original database and use a fresh workspace instead. Allow sufficient disk space for the CSV, database and temporary import files.

### D. Start the API and create a local administrator

From the repository root:

```powershell
.\backend\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The database must exist before startup. Application startup initializes the required supporting tables. Once the backend has started successfully, use a second terminal from the repository root to create a local admin if one does not exist:

```powershell
.\backend\venv\Scripts\python.exe -m backend.create_admin
```

Enter a unique username, email and password of at least 12 characters. No shared or default credentials are provided. The admin can provision Analyst and Manager accounts for role-based demonstrations.

API documentation: http://127.0.0.1:8000/docs

### E. Start the frontend

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and sign in with the account you created. The frontend defaults to `http://127.0.0.1:8000`. To override it, set `VITE_API_URL` in a local `frontend/.env.local` file before starting or building the application. Vite variables are public client configuration, not a place for secrets.

### F. Build and check the application

```powershell
# From the repository root
.\backend\venv\Scripts\python.exe -m compileall -q backend
.\backend\venv\Scripts\python.exe -m pip check
cd frontend
npm run lint
npm run build
```

These instructions reflect the local development setup and the reviewed dataset importer. A complete fresh-machine installation has not been independently tested.

## 10. Testing and demonstration

Development checks reported by the project team:

| Check group | Result |
|---|---:|
| Backend module and API checks (manual and mock-based) | 72/72 |
| Multi-step frontend checks | 7/7 |
| Python compilation, dependency check, frontend lint and build | 4/4 |
| Final regression checklist | 10/10 |

These counts describe development checks, not an independently audited automated test suite. The final regression checklist covered unsupported commands, missing transactions, skipped dependent actions, role denial, cancellation, expired and consumed tokens, audit pagination and isolation, login/logout and mobile layout.

### Suggested five-minute demonstration

1. Sign in and show the financial overview and transaction explorer.
2. Submit a read-only compound objective and show its executed steps.
3. Submit a three-step investigation and escalation objective. Inspect the preview and approve it.
4. Show the generated investigation ID, verified Escalated status, and matching audit timeline.
5. Demonstrate a missing-transaction failure or unsupported request and show that unsafe or dependent actions are not executed.

## 11. Limitations and future scope

- The natural-language interface supports defined action families and compound templates, not arbitrary objectives or globally optimal workflow synthesis.
- Risk scoring is deterministic and uses synthetic data. It is not a production fraud-detection model.
- Multi-step writes are verified and fail-stop, but not atomic as a group. Automatic rollback, crash recovery and exactly-once delivery are not implemented.
- SQLite is suitable for the current local prototype; concurrent production workloads, horizontal scalability, remote database hosting and performance benchmarks need further work.
- Production HTTPS, rate limiting, comprehensive security auditing and cloud deployment are outside the verified submission scope.
- Future work can extend the action catalog, add constrained semantic intent interpretation, strengthen audit integrity and implement durable workflow recovery.

## 12. Hackathon submission

**Event:** SpectoV National Hackathon (SNH'26)  
**Problem statement:** WebIntentOS (SNH-WD-05)  
**Project:** TransVigil  
**Repository:** [Nilesh896/OpsPilot](https://github.com/Nilesh896/OpsPilot)

The current submission is intended to be demonstrated through a working local application and a recorded demo. It is an educational prototype, not a certified financial monitoring product.
