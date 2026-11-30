# దుకాణ్ సాథీ (Dukan Shati)

<p align="center">
  <img src="docs/demo/assets/dukan-shati-youtube-thumbnail.png" alt="Dukan Shati — Your Shop's Voice-First Assistant" width="100%" />
</p>

<p align="center">
  <strong>Voice-First AI Bookkeeping Assistant for Indian Kirana Stores</strong><br />
  <em>Bilingual Voice Capture • Mandatory 2-Step Financial Safety • Pure Integer-Paise Accounting</em>
</p>

<p align="center">
  <a href="https://youtu.be/LdlShvv0FG4"><img src="https://img.shields.io/badge/YouTube-Watch%20Demo%20Video-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube Demo" /></a>
  <a href="https://github.com/ramritheesh/dukan-shati"><img src="https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Repo" /></a>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 18" />
  <img src="https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Tests-41%20Passed-10B981?style=for-the-badge" alt="41 Passed Tests" />
</p>

---

## Table of Contents

1. [Demo and Interface Tour](#demo-and-interface-tour)
2. [Project Overview and Problem](#project-overview-and-problem)
3. [Quickstart with Docker Compose](#quickstart-with-docker-compose)
4. [Local Development Setup](#local-development-setup)
5. [Voice Workflow and Financial Safety](#voice-workflow-and-financial-safety)
6. [System Architecture and Tech Stack](#system-architecture-and-tech-stack)
7. [Verified Automated Tests](#verified-automated-tests)
8. [Speech Recognition Requirements and Limitations](#speech-recognition-requirements-and-limitations)
9. [Verified REST API Reference](#verified-rest-api-reference)
10. [Project Structure and Roadmap](#project-structure-and-roadmap)

---

## Demo and Interface Tour

### Watch the Live Product Demonstration
[![Dukan Shati Demo Video](https://img.shields.io/badge/YouTube-Watch%20Full%20Demo%20(2m%2028s)-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://youtu.be/LdlShvv0FG4)

> **Verified Access:** The video demonstration is hosted publicly on YouTube at [https://youtu.be/LdlShvv0FG4](https://youtu.be/LdlShvv0FG4) and is accessible directly without signing in.

The demo illustrates spoken Telugu audio transcription, local entity parsing, partial cash settlement editing, real-time ledger updates, customer credit khata management, and spoken balance queries.

### Dual-Surface User Experience

Dukan Shati is optimized for both desktop counter terminals and mobile touchscreen smartphones:

#### Desktop Counter View
![Dukan Shati Desktop Dashboard](docs/screenshots/desktop.png)
*Desktop Counter View: Real-time financial metrics (Total Udhar, Total Jama, Cash Sales), active server health indicator, central voice assistant recording panel, interactive demo presets, and live transaction ledger.*

#### Mobile Touch Layout
<p align="center">
  <img src="docs/screenshots/mobile.png" alt="Dukan Shati Mobile Interface" width="420" />
</p>
*Mobile Touch Layout: Single-column interface with large tap targets, high-contrast sunlight readability, customer khata balances, and one-tap quick settlements designed for active store counters.*

---

## Project Overview and Problem

### The Kirana Bookkeeping Challenge
Over **1.4 crore neighborhood kirana stores** across India drive 75%–80% of consumer retail sales ([Press Information Bureau, Government of India](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2272311&lang=1&reg=3)). However, store accounting at the retail counter faces daily operational friction:
- **Peak Hour Bottlenecks:** Stopping to write ledger entries during morning and evening rush hours slows down counter service.
- **Misplaced Informal Credit (*Udhar*):** Debts jotted on scraps of paper or notebook margins are easily lost or forgotten.
- **Manual Calculation Errors:** Mental arithmetic across handwritten ledger pages leads to reconciliation mistakes and customer disputes.
- **Unreconciled Partial Payments:** Tracking upfront partial cash payments against total credit bills is difficult in paper diaries.

### The Dukan Shati Solution
**Dukan Shati (దుకాణ్ సాథీ)** is a voice-first bookkeeping assistant tailored for Indian grocery store merchants. It records customer credit (*Udhar*), repayments (*Jama*), direct cash sales, upfront partial payments, and answers balance queries using natural spoken sentences in **Telugu** (`te-IN`), **Romanized Telugu**, and **Indian English** (`en-IN`).

- **Hands-Free Voice Entry:** Tap the microphone once and speak naturally in Telugu or English.
- **Deterministic Local Entity Parsing:** Fast, rule-based extraction of intent, customer name, and monetary amounts without third-party LLM costs.
- **Mandatory Two-Step Financial Safety:** Spoken sentences never write directly to the database. An editable confirmation card ensures shopkeeper verification before saving.
- **Upfront Partial Cash Settlements:** Record a credit purchase, immediate cash paid, and remaining debt in a single atomic transaction.
- **Integer-Paise Accounting:** Eliminates floating-point rounding errors by storing all currency values as integer paise (`₹1 = 100 paise`).

---

## Quickstart with Docker Compose

Run the entire application stack with a single command:

```bash
# Clone the repository
git clone https://github.com/ramritheesh/dukan-shati.git
cd dukan-shati

# Start containers with Docker Compose
docker compose up --build
```

### Accessing the Application
- **Frontend Web Application:** [`http://localhost:3000`](http://localhost:3000)
- **API Reverse Proxy (Nginx):** [`http://localhost:3000/api/`](http://localhost:3000/api/)
- **API Health Check:** [`http://localhost:3000/api/health`](http://localhost:3000/api/health)

### Docker Configuration Summary
- `docker-compose.yml` launches two isolated services:
  - `dukan-shati-frontend`: Nginx reverse proxy listening on port `3000`, serving built React assets and proxying `/api/` traffic. Port `3000:3000` is mapped to the host.
  - `dukan-shati-backend`: FastAPI application exposing port `8000` on the internal Docker network.
- **Persistent Storage:** SQLite database file is stored in a named Docker volume (`sqlite_data:/app/data`) preserving transaction records across container restarts.

To stop the containers:
```bash
docker compose down
```

---

## Local Development Setup

For local development without Docker:

### 1. Backend Setup (FastAPI & Python 3.13)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Start backend server on port 8000
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive Swagger UI: [`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs)
- Backend Health Check: [`http://127.0.0.1:8000/api/health`](http://127.0.0.1:8000/api/health)

### 2. Frontend Setup (React 18 & Vite)
```bash
cd frontend
npm install

# Start Vite development server
npm run dev
```
- Development UI: [`http://localhost:5173`](http://localhost:5173) (Vite proxies `/api` calls to `http://localhost:8000`).

---

## Voice Workflow and Financial Safety

### 4-Stage Transaction Lifecycle
```
[ 1. Voice Capture ] ──> [ 2. Local Entity Parsing ] ──> [ 3. Confirmation Card ] ──> [ 4. Atomic Ledger Commit ]
Web Speech API (te-IN)    Deterministic Regex Parser       Merchant Visual Review       SQLite DB (Integer Paise)
```

1. **Voice Capture:** The merchant taps the microphone. The browser captures audio and produces a transcript in Telugu or Indian English.
2. **Local Entity Parsing:** The backend regex/phonetic engine identifies intent (`CREDIT`, `PAYMENT`, `CASH_SALE`, `BALANCE_QUERY`), customer name, and amounts.
3. **Mandatory Confirmation Card:** Extracted fields are displayed in an editable draft card. The merchant can adjust names or amounts before confirming. No audio input ever writes directly to the database.
4. **Atomic Ledger Commit:** On confirmation, a single database transaction writes the ledger record and recalculates running customer balances.

### Financial Safeguards
- **Integer-Paise Precision:** All currency amounts are stored and calculated as integers in paise (`₹500.50` = `50050` paise). This completely prevents floating-point drift (such as `0.1 + 0.2 = 0.30000000000000004`).
- **Partial Cash Settlement:** When a customer buys goods on credit and pays part of the bill upfront (e.g. ₹500 bill, ₹200 paid now), the system records both events atomically, logging a net balance increase of ₹300.
- **Cash Sales Isolation:** Walk-in cash sales are tracked in cash metrics without attaching debt to customer accounts.
- **Cross-Script Name Resolution:** Aliases ensure Telugu script names and Romanized phonetic spellings resolve to the same customer entity (e.g., `రాము` and `Ramu`).

---

## System Architecture and Tech Stack

### Architecture Diagram

```mermaid
graph TD
    User([Merchant / Shopkeeper]) -->|Voice / Touch| UI[React 18 + Vite Frontend]

    subgraph Client Layer [Browser Interface - http://localhost:3000]
        UI --> Speech[Web Speech API te-IN / en-IN]
        UI --> State[Confirmation State & Form Controls]
    end

    subgraph Gateway [Nginx Reverse Proxy]
        UI -->|HTTP Requests| Nginx[Nginx :3000]
        Nginx -->|/api/*| FastAPI
    end

    subgraph Backend Layer [FastAPI Application - :8000]
        FastAPI[FastAPI Application] --> Parser[Deterministic Parser app/parser.py]
        FastAPI --> Ledger[Ledger Engine app/ledger.py]
    end

    subgraph Persistence [Storage]
        Ledger --> DB[(SQLite Database /app/data/dukan.db)]
    end
```

### Technology Stack
| Layer | Technologies | Key Role |
| :--- | :--- | :--- |
| **Frontend** | React 18, TypeScript 5.7, Tailwind CSS, Vite | Responsive UI, sound-wave animations, confirmation flows |
| **Speech Engine** | Browser Web Speech API (`webkitSpeechRecognition`) | In-browser speech capture for Telugu (`te-IN`) & English (`en-IN`) |
| **Backend API** | Python 3.13, FastAPI 0.115+, Pydantic v2 | RESTful routing, schema validation, CORS management |
| **Entity Parser** | Python Regex & Phonetic Heuristics | Zero-cost deterministic intent, entity, and amount parsing |
| **Database** | SQLite 3 via SQLAlchemy 2.0 | Lightweight embedded ACID persistence with integer constraints |
| **Containerization** | Docker, Docker Compose, Nginx Alpine | Multi-stage production container build and reverse proxy |

---

## Verified Automated Tests

The test suite validates parsing accuracy, arithmetic integrity, ledger calculations, and frontend components:

### Backend Test Suite (Pytest)
```bash
cd backend
pytest -v
```
**Results: 41 passed in 1.11s**
- `test_cross_script_identity.py`: Telugu Unicode and Romanized name alias resolution.
- `test_health.py`: Endpoint availability and database connectivity.
- `test_ledger.py`: Integer-paise calculations, balance updates, and partial payment handling.
- `test_ledger_workflow.py`: End-to-end transactional workflows and idempotency.
- `test_parser.py`: Intent recognition across Telugu, Telugish, and Indian English sentences.

### Frontend Test Suite (Vitest)
```bash
cd frontend
npm test
```
**Results: 3 test suites passed**
- Currency and date formatting utilities.
- Speech recognition fallback handlers.
- Confirmation card workflow and manual edit verification.

### Production Build Verification
```bash
cd frontend
npm run build
```
*TypeScript compilation (`tsc -b`) and Vite production bundle build succeed with zero errors.*

---

## Speech Recognition Requirements and Limitations

1. **Browser Environment & Verified Physical Testing:**
   - **Telugu microphone speech recognition was physically tested successfully in Chrome.** Live spoken Telugu capture and transcription were verified on desktop and mobile viewports.
   - The application relies on the browser implementation of the [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API) (`webkitSpeechRecognition`).
   - Speech recognition support varies across browsers and operating systems, and Chrome is the primary verified browser for Telugu speech recognition in this prototype.
   - *Fallback:* Interactive demo presets and keyboard inputs are built into the interface for environments without speech recognition support.
2. **Internet Dependency:**
   - The browser Web Speech API requires active internet connectivity for live speech transcription. Fully offline speech recognition is not supported in the current prototype.
3. **Probabilistic Input & Safety Safeguard:**
   - Counter noise, ceiling fans, and regional accents make speech capture probabilistic. The system **never assumes 100% speech accuracy**.
   - *Safeguard:* Spoken input never commits directly to the ledger; every transaction requires visual shopkeeper confirmation.
4. **Prototype Cost Profile:**
   - The current prototype does not integrate separately billed third-party speech or LLM APIs. Standard hosting and infrastructure costs apply in production.

---

## Verified REST API Reference

All backend API routes are registered under the `/api` prefix and served via Nginx on `http://localhost:3000/api/` (or directly at `http://localhost:8000/api/` during local backend development):

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health status and database connectivity |
| `POST` | `/api/voice/parse` | Parse raw voice transcript into structured transaction data |
| `POST` | `/api/transactions/confirm` | Commit verified transaction to the ledger (atomic) |
| `GET` | `/api/transactions` | Retrieve recent ledger transactions (supports `?limit=50`) |
| `GET` | `/api/summary` | Aggregate ledger metrics (total credit, payments, cash sales) |
| `POST` | `/api/voice/query` | Process spoken customer balance inquiries |
| `GET` | `/api/customers` | List active customers and their current balances |
| `GET` | `/api/customers/{id}/balance` | Get specific customer outstanding balance |
| `GET` | `/api/customers/{id}/ledger` | Get detailed transaction and payment history for a customer |
| `POST` | `/api/customers/{id}/payments` | Record direct manual customer payment |

### Key API Examples

#### 1. Parse Voice Transcript (`POST /api/voice/parse`)
```bash
curl -X POST http://localhost:3000/api/voice/parse \
  -H "Content-Type: application/json" \
  -d '{"transcript": "రమేష్ 500 ఉధార్ ఇచ్చాను", "language": "te"}'
```
*Response:*
```json
{
  "status": "SUCCESS",
  "intent": "CREDIT",
  "customer_name": "రమేష్",
  "amount_paise": 50000,
  "amount_inr": "₹500",
  "original_transcript": "రమేష్ 500 ఉధార్ ఇచ్చాను",
  "detected_language": "te"
}
```

#### 2. Confirm Transaction (`POST /api/transactions/confirm`)
```bash
curl -X POST http://localhost:3000/api/transactions/confirm \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "రమేష్",
    "type": "CREDIT",
    "amount_paise": 50000,
    "paid_now_paise": 20000,
    "items": "Grocery items"
  }'
```
*Response:* Commits a ₹500 credit transaction with a ₹200 upfront cash payment, updating Ramesh's outstanding balance to ₹300.

#### 3. Voice Balance Inquiry (`POST /api/voice/query`)
```bash
curl -X POST http://localhost:3000/api/voice/query \
  -H "Content-Type: application/json" \
  -d '{"query": "రమేష్ ఎంత ఇవ్వాలి?", "language": "te"}'
```
*Response:*
```json
{
  "customer_name": "రమేష్",
  "customer_found": true,
  "outstanding_balance_paise": 30000,
  "outstanding_balance_inr": "₹300",
  "spoken_response_te": "రమేష్ బాకీ ₹300 ఉంది.",
  "spoken_response_en": "Ramesh owes ₹300."
}
```

---

## Project Structure and Roadmap

### Directory Structure
```
dukan-shati/
├── backend/
│   ├── app/
│   │   ├── routes/            # Route modules (health, voice, transactions, customers)
│   │   ├── database.py        # SQLite database connection & session setup
│   │   ├── models.py          # SQLAlchemy ORM models (Customer, Transaction, PaymentRecord)
│   │   ├── schemas.py         # Pydantic v2 validation models
│   │   ├── parser.py          # Deterministic regex & phonetic parsing engine
│   │   └── ledger.py          # Integer-paise calculations & alias resolution
│   ├── tests/                 # 41 Pytest unit & integration tests
│   ├── Dockerfile             # Multi-stage Python backend container
│   └── requirements.txt
├── frontend/
│   ├── src/                   # React components, hooks, voice capture, and types
│   ├── tests/                 # Vitest frontend unit tests
│   ├── nginx.conf             # Nginx reverse proxy configuration (port 3000)
│   ├── Dockerfile             # Multi-stage frontend container build
│   └── package.json
├── docs/                      # Screenshots, demo assets, and pitch deck
├── docker-compose.yml         # Container orchestration configuration
└── README.md
```

### Roadmap & Planned Validation
- **Current Verified Status:** Web application, Telugu/English voice capture, local regex parsing, two-step confirmation card, partial payments, integer-paise accounting, and 41 passing tests.
- **Proposed 30-Store Pilot (Planned — Has Not Started):** A structured 4-week field usability trial across 30 kirana stores in Hyderabad and Vijayawada is proposed to evaluate real-world counter adoption. No field data has been collected yet.
- **Future Enhancements:** On-device acoustic transcription models (e.g. Sherpa-ONNX) for offline operation; multi-terminal counter sync; optional WhatsApp statement dispatch.

---

## Contributing and Project Status

Contributions are welcome! Please fork the repository, create a feature branch, verify that all backend (`pytest`) and frontend (`npm test && npm run build`) tests pass, and submit a pull request.

Developed as an open-source project for the **Scaler × Wispr Flow India Voice-First Hackathon**.
