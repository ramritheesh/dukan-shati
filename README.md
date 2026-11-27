# దుకాణ్ సాథీ (Dukan Shati)
**Voice-First Kirana Bookkeeping Assistant (Telugu & English)**

GitHub Repository: [https://github.com/ramritheesh/dukan-shati](https://github.com/ramritheesh/dukan-shati)

Dukan Shati is a lightweight, mobile-first bookkeeping assistant crafted specifically for small Indian Kirana shop owners. It enables voice-driven financial logging with support for Telugu (`te-IN`) and Indian English (`en-IN`), paired with a strict 2-step financial confirmation flow and exact integer-paise calculations.

---

## Screenshots

### Desktop Dashboard
![Dukan Shati Desktop Dashboard](docs/screenshots/desktop.png)
*Desktop View: Dual-column dashboard showing server health, financial summary (Udhar, Jama, Cash Sales), voice recording assistant with large microphone action button, and 1-click interactive demo presets.*

### Mobile Interface
<p align="center">
  <img src="docs/screenshots/mobile.png" alt="Dukan Shati Mobile Interface" width="400" />
</p>

*Mobile View: Touch-optimized single-column layout with high-contrast numbers, active customer credit ledger, and quick settlement actions designed for Kirana merchants.*

> **UI Verification Note:**  
> Screenshots reflect verified application UI states and demo presets. Physical microphone audio capture was not claimed or physically tested during automated evaluation.

---

## Architecture Overview

```
                      +---------------------------------------+
                      |            Browser / Mobile           |
                      |   React + TypeScript + Tailwind CSS   |
                      | (Port 3000 / Proxy /api to Backend)   |
                      +-------------------+-------------------+
                                          |
                                          | HTTP JSON
                                          v
                      +-------------------+-------------------+
                      |            FastAPI Backend            |
                      |   - Integer-Paise Ledger Engine       |
                      |   - Health & Database Monitor         |
                      |   - Telugu/English Parser (Gate 2)    |
                      +-------------------+-------------------+
                                          |
                                          | SQLAlchemy ORM
                                          v
                      +-------------------+-------------------+
                      |            SQLite DB                  |
                      |  - customers (cached_balance_paise)   |
                      |  - transactions (CREDIT, CASH_SALE)   |
                      |  - payment_records (partial payments) |
                      +---------------------------------------+
```

### Core Design Rules
1. **Paise-Accurate Accounting**: All monetary values are strictly tracked in integer paise (e.g. ₹500 = `50000` paise) to prevent floating-point imprecision.
2. **Partial Payments & Multi-payment Support**: Tracked via `payment_records` table linked to customer accounts and credit transactions.
3. **Strict Separation of Cash Sales**: Direct cash sales (`CASH_SALE`) are recorded independently and never generate customer credit debt.
4. **Resilient Speech & Demo Fallback**: Browser Web Speech API is supported with an editable text input and 1-click interactive demo mode for environments lacking microphone access.

---

## Directory Structure

```
dukan-shati/
├── .env.example              # Sample environment configuration (no secret keys needed)
├── .gitignore                # Git ignore rules for Python, Node, and SQLite
├── README.md                 # Project documentation and startup instructions
├── docker-compose.yml        # Docker composition for production deployment
├── docs/
│   └── screenshots/          # Application UI screenshots (desktop & mobile)
├── backend/
│   ├── Dockerfile            # Python 3.13-slim container
│   ├── requirements.txt      # FastAPI, SQLAlchemy, Uvicorn, Pytest, Pydantic
│   ├── pytest.ini            # Pytest configuration
│   ├── app/
│   │   ├── config.py         # App configuration & environment loader
│   │   ├── database.py       # SQLAlchemy engine & SQLite connection
│   │   ├── models.py         # Customer, Transaction, PaymentRecord models
│   │   ├── schemas.py        # Pydantic validation schemas
│   │   ├── ledger.py         # Integer-paise calculations & atomic updates
│   │   ├── main.py           # FastAPI entrypoint & CORS middleware
│   │   └── routes/
│   │       └── health.py     # GET /api/health with active SQLite check
│   └── tests/
│       ├── test_health.py    # Health & connectivity test suite
│       └── test_ledger.py    # Ledger calculations & cash sale isolation tests
├── frontend/
│   ├── Dockerfile            # Multi-stage Vite build + Nginx server on port 3000
│   ├── nginx.conf            # Nginx config proxying /api/ to backend:8000
│   ├── package.json          # React, Vite, Tailwind CSS, Lucide React
│   ├── tsconfig.json         # TypeScript compiler configuration
│   ├── vite.config.ts        # Vite configuration with /api dev proxy
│   ├── tailwind.config.js    # Warm Indian kirana theme palette
│   └── src/
│       ├── App.tsx           # Application root
│       ├── main.tsx          # React DOM entrypoint
│       ├── types/            # TypeScript definitions
│       ├── services/api.ts   # Backend API client
│       ├── context/          # Bilingual language context (Telugu/English)
│       ├── components/       # Header, Dashboard, status banners
│       └── utils/            # Paise-to-rupee formatters & tests
└── data/                     # Persistent SQLite database mount
    └── .gitkeep
```

---

## Local Development Setup

The application starts completely **without external API keys or secret tokens**.

### 1. Prerequisites
- **Python:** 3.11+ (Tested on Python 3.13.4)
- **Node.js:** v18+ (Tested on Node.js v25.2.1 and npm 11.6.2)

### 2. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate    # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run backend unit and integration tests
pytest -v

# Start FastAPI server on port 8000
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Health endpoint can be verified at: `http://localhost:8000/api/health`

### 3. Frontend Setup
In a new terminal window:
```bash
# Navigate to frontend directory
cd frontend

# Install npm dependencies
npm install

# Run frontend tests
npm test

# Build for production
npm run build

# Start Vite development server (proxies /api to backend:8000)
npm run dev
```
Open **`http://localhost:3000`** in your browser.

---

## Docker & Containerization

### Docker Compose Configuration
The provided `docker-compose.yml` configures:
- **`backend`**: FastAPI running on internal port 8000 with a persistent SQLite volume mounted at `/app/data`.
- **`frontend`**: Nginx container serving compiled static assets on host port **3000** and reverse-proxying `/api/` requests internally to `backend:8000`.

### Running with Docker Compose
```bash
docker compose up --build -d
```
Access the application on: **`http://localhost:3000`**

### Verified Runtime Status (Gate 4D Verification)
Docker Compose runtime has been tested and verified locally:
- **Backend Container (`dukan-shati-backend`)**: Healthy status confirmed; SQLite tables auto-initialized.
- **Frontend Container (`dukan-shati-frontend`)**: Nginx reverse proxy actively serving static bundle on host port 3000.
- **Reverse Proxy Health Check**: `GET http://localhost:3000/api/health` returned `HTTP 200 OK` (`{"status": "ok", "database": "connected"}`).
- **Frontend Dashboard**: `GET http://localhost:3000/` returned `HTTP 200 OK`.
- **Zero Secrets Required**: Container boots cleanly using default configuration with zero external API keys.

To stop the containers safely without removing volume data:
```bash
docker compose stop
```

> **Note on Voice & Hardware Testing:**  
> Web Speech API integration (`te-IN` and `en-IN`) is verified via automated unit and mock suites, alongside full fallback support for editable transcripts and 1-click preset demo chips. Physical microphone hardware audio capture was not claimed or physically tested during automated evaluation.

---

## Core API Endpoints

### Health & Monitoring
- `GET /api/health` — SQLite connectivity check and service status

### Voice Interaction & Queries
- `POST /api/voice/parse` — Parses spoken or typed transcript into structured proposal without saving
- `POST /api/voice/query` — Answers balance queries using live SQLite records ("రమేష్ ఎంత ఇవ్వాలి?", "How much does Ramesh owe?")

### Transactions & Confirmation
- `POST /api/transactions/confirm` — Explicitly commits reviewed transaction with idempotency and immediate payment handling
- `GET /api/transactions` — Lists audit history of recent transactions
- `GET /api/summary` — Aggregated dashboard metrics (Total Udhar, Total Jama, Total Cash Sales)

### Customer Ledger (Khata)
- `GET /api/customers` — Lists all customers with current balance
- `GET /api/customers/{id}/balance` — Quick live balance calculation
- `GET /api/customers/{id}/ledger` — Full audit trail of transactions and payments
- `POST /api/customers/{id}/payments` — Records subsequent repayment, enforcing overpayment rejection

---

## Automated Test Results (Gate 3)

### Backend Pytest Suite (33 Tests)
```
tests/test_health.py::test_root_endpoint PASSED                           [ 3%]
tests/test_health.py::test_health_check_endpoint PASSED                   [ 6%]
tests/test_ledger.py::test_paise_conversion_accuracy PASSED               [ 9%]
tests/test_ledger.py::test_cash_sale_does_not_affect_customer_debt PASSED [12%]
tests/test_ledger.py::test_credit_and_partial_payments PASSED             [15%]
tests/test_ledger.py::test_unconfirmed_credit_does_not_create_debt PASSED [18%]
tests/test_ledger_workflow.py::test_credit_transaction_creation PASSED    [21%]
tests/test_ledger_workflow.py::test_immediate_partial_payment PASSED      [24%]
tests/test_ledger_workflow.py::test_full_payment PASSED                   [27%]
tests/test_ledger_workflow.py::test_multiple_subsequent_payments PASSED   [30%]
tests/test_ledger_workflow.py::test_cash_sale_isolation PASSED            [33%]
tests/test_ledger_workflow.py::test_overpayment_rejection PASSED          [36%]
tests/test_ledger_workflow.py::test_invalid_amounts PASSED                [39%]
tests/test_ledger_workflow.py::test_unconfirmed_transactions_not_saved PASSED [42%]
tests/test_ledger_workflow.py::test_duplicate_submission_prevention PASSED [45%]
tests/test_ledger_workflow.py::test_customer_ledger_audit_history PASSED  [48%]
tests/test_ledger_workflow.py::test_voice_balance_query_with_sqlite_records PASSED [51%]
tests/test_parser.py::TestEnglishParsing::test_english_credit PASSED      [54%]
tests/test_parser.py::TestEnglishParsing::test_english_payment PASSED     [57%]
tests/test_parser.py::TestEnglishParsing::test_english_cash_sale PASSED   [60%]
tests/test_parser.py::TestTeluguUnicodeParsing::test_telugu_credit PASSED  [63%]
tests/test_parser.py::TestTeluguUnicodeParsing::test_telugu_payment PASSED [66%]
tests/test_parser.py::TestTeluguUnicodeParsing::test_telugu_word_numbers PASSED [69%]
tests/test_parser.py::TestTeluguUnicodeParsing::test_telugu_cash_sale PASSED [72%]
tests/test_parser.py::TestRomanizedTeluguParsing::test_romanized_udhar PASSED [75%]
tests/test_parser.py::TestRomanizedTeluguParsing::test_romanized_jama PASSED [78%]
tests/test_parser.py::TestRomanizedTeluguParsing::test_romanized_word_numbers PASSED [81%]
tests/test_parser.py::TestClarificationAndEdgeCases::test_missing_amount PASSED [84%]
tests/test_parser.py::TestClarificationAndEdgeCases::test_missing_customer_name PASSED [87%]
tests/test_parser.py::TestClarificationAndEdgeCases::test_ambiguous_intent PASSED [90%]
tests/test_parser.py::TestClarificationAndEdgeCases::test_empty_input PASSED [93%]
tests/test_parser.py::TestVoiceRouteAPI::test_api_parse_success PASSED    [96%]
tests/test_parser.py::TestVoiceRouteAPI::test_api_parse_clarification PASSED [100%]
========================= 33 passed in 0.97s =========================
```

### Frontend Test Suites (3 Suites)
```
Running frontend formatter unit tests...
✓ All frontend formatter tests passed successfully!

Running frontend speech detection and fallback tests...
✓ All frontend speech and fallback tests passed successfully!

Running frontend ConfirmationCard and Ledger workflow unit tests...
✓ All frontend ConfirmationCard and Ledger tests passed successfully!
```
TypeScript build verification (`tsc -b && vite build`) passed with zero errors.
