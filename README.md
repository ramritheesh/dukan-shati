# దుకాణ్ సాథీ (Dukan Shati)

A voice-first bookkeeping assistant for Indian kirana (grocery) stores that captures spoken credit (*Udhar*), repayments (*Jama*), cash sales, and balance queries in Telugu (`te-IN`), Romanized Telugu, and Indian English (`en-IN`), enforces a mandatory two-step confirmation card before writing, and stores all currency amounts in integer paise (`₹1 = 100 paise`).

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-46%20Backend%20%2B%203%20Frontend%20Passed-10B981)

---

## Demo & Screenshots

- **YouTube Walkthrough:** [Watch the live Dukan Shati demo](https://youtu.be/LdlShvv0FG4) (demonstrating spoken Telugu transcription, partial cash settlement editing, and ledger updates).

### Desktop Counter View
![Dukan Shati Desktop Dashboard](docs/screenshots/desktop.png)

### Mobile Touch Layout
<p align="center">
  <img src="docs/screenshots/mobile.png" alt="Dukan Shati Mobile Interface" width="380" />
</p>

---

## Problem Statement

Counter bookkeeping at neighborhood kirana stores suffers from rush-hour delays, misplaced paper *udhar* notes, mental arithmetic errors, and difficulty tracking upfront partial cash payments on credit bills. Dukan Shati reduces entry friction through voice capture while preventing speech-recognition mistakes from corrupting financial records.

---

## Key Features

- **Bilingual Deterministic Voice Parser (`backend/app/parser.py`):** Extracts intent (`CREDIT`, `PAYMENT`, `CASH_SALE`, `BALANCE_QUERY`), customer name, and amounts from Telugu Unicode digits/words, Romanized Telugu, and Indian English without external LLM API costs.
- **Mandatory Two-Step Confirmation (`ConfirmationCard.tsx`):** Parsed transcripts populate an editable draft card; audio never writes directly to the database.
- **Integer-Paise Atomic Ledger (`backend/app/ledger.py`, `models.py`):** Stores all monetary amounts as positive integers in paise (`CheckConstraint("amount_paise > 0")`), separates walk-in `CASH_SALE` entries from customer credit debt, supports upfront partial cash settlements atomically, and enforces idempotency keys (`idempotency_key`) to block duplicate submissions.
- **Cross-Script Customer Identity Resolution:** Bidirectional alias table (`COMMON_NAME_ALIASES`) ensures spoken Telugu names and Romanized spellings (e.g., `రమేష్` and `Ramesh`) resolve to the same customer ledger.
- **Environment-Validated CORS (`backend/app/config.py`):** Rejects wildcard `*` origins when `allow_credentials=True` and requires explicit `CORS_ORIGINS` when `ENV=production`.

---

## Architecture Overview

```mermaid
flowchart TD
    User["Shopkeeper (Voice / Touch)"] --> UI["React 18 + TypeScript Frontend"]
    UI -->|Browser Web Speech API| Speech["Transcript (te-IN / en-IN)"]
    Speech -->|POST /api/voice/parse| FastAPI["FastAPI Backend (:8000)"]
    UI -->|Nginx Reverse Proxy :3000| FastAPI
    FastAPI --> Parser["Deterministic Regex & Phonetic Parser"]
    Parser --> Draft["Editable Confirmation Card (No DB Write)"]
    Draft -->|Shopkeeper Confirms: POST /api/transactions/confirm| Ledger["Integer-Paise Ledger Service"]
    Ledger --> DB[("SQLite via SQLAlchemy 2.0")]
```

### Database Schema (`backend/app/models.py`)

| Table | Purpose | Key Integrity Controls |
|---|---|---|
| `customers` | Customer profile and `cached_balance_paise` | Unique `normalized_name` |
| `transactions` | `CREDIT`, `PAYMENT`, and `CASH_SALE` records | `amount_paise > 0`, unique `idempotency_key`, `status` |
| `payment_records` | Full/partial repayments linked to customer/transaction | `amount_paise > 0`, unique `idempotency_key`, `payment_method` |

---

## Technology Stack

| Layer | Technologies | Purpose |
|---|---|---|
| Frontend | React 18, TypeScript 5.7, Vite 6, Tailwind CSS | Responsive desktop/mobile counter UI and confirmation flow |
| Speech Capture | Browser Web Speech API (`webkitSpeechRecognition`) | Client-side Telugu and English speech-to-text |
| Backend | Python 3.13, FastAPI 0.115, Pydantic v2, SQLAlchemy 2.0 | REST API, validation, integer-paise ledger, CORS config |
| Database | SQLite 3 (`data/dukan.db`) | Embedded ACID persistence (`sqlite_data` volume in Docker) |
| Containers & CI | Docker, Nginx Alpine, Docker Compose, GitHub Actions | Reverse proxy (`:3000`), backend/frontend/compose CI jobs |

---

## Project Structure

```text
dukan-shati/
├── .env.example                 # Sample backend/frontend environment configuration
├── .github/workflows/ci.yml     # CI: backend pytest, frontend test/build, compose validation
├── docker-compose.yml           # Orchestrates frontend (Nginx :3000) and backend (:8000)
├── backend/
│   ├── app/
│   │   ├── config.py            # Env loading, SQLite path setup, CORS_ORIGINS parser
│   │   ├── main.py              # FastAPI app, lifespan DB init, CORS middleware
│   │   ├── models.py            # SQLAlchemy Customer, Transaction, PaymentRecord models
│   │   ├── schemas.py           # Pydantic v2 request/response schemas
│   │   ├── parser.py            # Telugu/Romanized/English deterministic parser
│   │   ├── ledger.py            # Integer-paise calculations & alias matching
│   │   └── routes/              # health.py, voice.py, transactions.py, customers.py
│   ├── tests/                   # 46 Pytest unit & API integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Dashboard, VoiceAssistant, ConfirmationCard, CustomerLedgerModal
│   │   ├── services/            # api.ts, speech.ts (+ .test.ts)
│   │   └── utils/               # formatters.ts (+ .test.ts)
│   ├── nginx.conf
│   ├── Dockerfile
│   └── package.json
└── docs/screenshots/            # desktop.png, mobile.png
```

---

## Prerequisites & Environment Configuration

- **Docker setup:** Docker and Docker Compose
- **Local setup:** Python `3.13` and Node.js `22` (or `20+`)

Copy `.env.example` to `.env` when customizing local settings:

```dotenv
APP_NAME=Dukan Shati
ENV=development
DEBUG=True
PORT=8000
DATABASE_URL=sqlite:///./data/dukan.db
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173

FRONTEND_PORT=3000
VITE_API_URL=/api
```

> **CORS Production Requirement:** `parse_cors_origins()` in `backend/app/config.py` rejects wildcard `*` with credentials and raises a `ValueError` if `ENV=production` is set without an explicit `CORS_ORIGINS` value. `docker-compose.yml` supplies `CORS_ORIGINS=${CORS_ORIGINS:-http://localhost:3000,http://127.0.0.1:3000}` by default.

---

## Running the Application

### Option 1: Docker Compose

```bash
git clone https://github.com/ramritheesh/dukan-shati.git
cd dukan-shati
docker compose up --build
```
- Frontend & Nginx reverse proxy: `http://localhost:3000`
- API health check: `http://localhost:3000/api/health`

*(Note: `docker compose config` syntax validation succeeded; live `docker compose up --build` container startup was not executed locally because Docker Desktop was not running during verification.)*

### Option 2: Local Development

**Terminal 1 — Backend (`dukan-shati/backend`):**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/health`

**Terminal 2 — Frontend (`dukan-shati/frontend`):**
```bash
cd frontend
npm ci
npm run dev
```
- Development UI: `http://localhost:3000` (Vite proxies `/api` to `http://127.0.0.1:8000`, configurable via `VITE_BACKEND_URL`).

---

## API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service and SQLite connectivity check |
| `POST` | `/api/voice/parse` | Parse transcript into intent, customer, and paise amount |
| `POST` | `/api/voice/query` | Answer spoken customer balance inquiry |
| `POST` | `/api/transactions/confirm` | Atomically commit confirmed credit/payment/cash sale |
| `GET` | `/api/transactions` | List recent transactions (`?limit=50`) |
| `GET` | `/api/summary` | Aggregate store totals (credit, payments, cash sales) |
| `GET` | `/api/customers` | List customers and cached paise balances |
| `GET` | `/api/customers/{id}/balance` | Get customer balance |
| `GET` | `/api/customers/{id}/ledger` | Get customer transaction & payment history |
| `POST` | `/api/customers/{id}/payments` | Record manual repayment |

*Example parse call:*
```bash
curl -X POST http://127.0.0.1:8000/api/voice/parse \
  -H "Content-Type: application/json" \
  -d '{"transcript": "రమేష్ 500 ఉధార్ ఇచ్చాను", "language": "te"}'
```

---

## Testing & CI

### Backend Suite (`dukan-shati/backend`)
```bash
cd backend
pytest -v
```
- **Local Verification (earlier clean venv run):** **46 passed** across `test_cors.py`, `test_cross_script_identity.py`, `test_health.py`, `test_ledger.py`, `test_ledger_workflow.py`, and `test_parser.py`.

### Frontend Suite & Build (`dukan-shati/frontend`)
```bash
cd frontend
npm test
npm run build
```
- **Local Verification (earlier run):** `npm test` (`node --import tsx` on `formatters.test.ts`, `speech.test.ts`, `ConfirmationCard.test.ts`) passed all **3 test scripts**; `npm run build` (`tsc -b && vite build`) succeeded with `0` errors.

### GitHub Actions CI
`.github/workflows/ci.yml` runs three jobs on `push` and `pull_request` to `main`—`backend` (`pip check`, `pytest -v`), `frontend` (`npm ci`, `npm test`, `npm run build`), and `compose-validate` (`docker compose config -q`)—and all three jobs pass on `main`.

---

## Limitations & Known Issues

- **Browser Speech API Constraints:** Live voice capture uses browser `webkitSpeechRecognition` (reported as manually tested in Chrome for Telugu in the original author notes; not exercised in automated tests); it requires active internet connectivity and is not supported uniformly across all browsers. Keyboard input and preset buttons remain available as fallbacks.
- **Rule-Based Parser Coverage:** `backend/app/parser.py` and `COMMON_NAME_ALIASES` in `backend/app/ledger.py` rely on deterministic regexes, Telugu number dictionaries, and 10 pre-registered bilingual name aliases rather than an ASR/LLM entity normalizer.
- **Container User & Local Docker:** `backend/Dockerfile` runs Uvicorn as `root`, and live `docker compose up --build` runtime remains unverified locally until Docker Desktop is started.
- **Prototype Status:** The proposed 30-store field pilot mentioned in early design notes has not started; no real store field data has been collected.
- **License:** No `LICENSE` file is currently present in the repository.

---

## Author

**Ram Ritheesh**
- GitHub: [github.com/ramritheesh](https://github.com/ramritheesh)
- LinkedIn: [linkedin.com/in/k-v-ram-ritheesh-068122300](https://www.linkedin.com/in/k-v-ram-ritheesh-068122300/)
