import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
from app.models import Customer, Transaction, PaymentRecord
from app.ledger import format_inr

from sqlalchemy.pool import StaticPool

# Set up test database with StaticPool so all connections share the same in-memory SQLite DB
engine = create_engine(
    "sqlite:///:memory:", 
    connect_args={"check_same_thread": False}, 
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_database():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_credit_transaction_creation():
    """Verify that confirming a credit transaction creates customer and updates balance atomically."""
    resp = client.post("/api/transactions/confirm", json={
        "customer_name": "Ramesh",
        "type": "CREDIT",
        "amount_paise": 50000,  # ₹500.00
        "paid_now_paise": 0,
        "items": "Rice 5kg",
        "original_transcript": "Ramesh ki 500 udhar",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["transaction"]["customer_name_raw"] == "Ramesh"
    assert data["transaction"]["amount_paise"] == 50000
    assert data["updated_balance_paise"] == 50000
    assert data["updated_balance_inr"] == "₹500.00"
    assert data["payment_record"] is None

    # Check customer table
    cust_resp = client.get("/api/customers")
    assert cust_resp.status_code == 200
    customers = cust_resp.json()
    assert len(customers) == 1
    assert customers[0]["name"] == "Ramesh"
    assert customers[0]["cached_balance_paise"] == 50000


def test_immediate_partial_payment():
    """Verify credit with upfront partial payment at time of purchase."""
    resp = client.post("/api/transactions/confirm", json={
        "customer_name": "Suresh",
        "type": "CREDIT",
        "amount_paise": 60000,  # ₹600.00
        "paid_now_paise": 20000, # ₹200.00 paid now
        "items": "Oil and sugar",
        "original_transcript": "Suresh 600 purchase, paid 200",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["transaction"]["amount_paise"] == 60000
    assert data["payment_record"]["amount_paise"] == 20000
    # Net debt should be 60000 - 20000 = 40000 paise (₹400.00)
    assert data["updated_balance_paise"] == 40000
    assert data["updated_balance_inr"] == "₹400.00"


def test_full_payment():
    """Verify customer settling their full balance."""
    # 1. Give ₹300 credit
    client.post("/api/transactions/confirm", json={
        "customer_name": "Kiran",
        "type": "CREDIT",
        "amount_paise": 30000,
        "paid_now_paise": 0,
    })
    # 2. Pay ₹300 in full
    resp = client.post("/api/transactions/confirm", json={
        "customer_name": "Kiran",
        "type": "PAYMENT",
        "amount_paise": 30000,
        "paid_now_paise": 0,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["updated_balance_paise"] == 0
    assert data["updated_balance_inr"] == "₹0.00"


def test_multiple_subsequent_payments():
    """Verify multiple partial repayments against outstanding credit."""
    # 1. Give ₹1000 credit
    c_resp = client.post("/api/transactions/confirm", json={
        "customer_name": "Venkat",
        "type": "CREDIT",
        "amount_paise": 100000,  # ₹1000
    })
    cust_id = c_resp.json()["customer"]["id"]

    # 2. Subsequent payment 1: ₹300 via /api/customers/{id}/payments
    p1 = client.post(f"/api/customers/{cust_id}/payments", json={
        "customer_id": cust_id,
        "amount_paise": 30000,
        "payment_method": "CASH",
    })
    assert p1.status_code == 200
    
    bal1 = client.get(f"/api/customers/{cust_id}/balance").json()
    assert bal1["outstanding_balance_paise"] == 70000

    # 3. Subsequent payment 2: ₹400 via /api/customers/{id}/payments
    p2 = client.post(f"/api/customers/{cust_id}/payments", json={
        "customer_id": cust_id,
        "amount_paise": 40000,
        "payment_method": "UPI",
    })
    assert p2.status_code == 200

    bal2 = client.get(f"/api/customers/{cust_id}/balance").json()
    assert bal2["outstanding_balance_paise"] == 30000  # Remaining ₹300.00


def test_cash_sale_isolation():
    """Verify that CASH_SALE never creates customer debt or touches khata."""
    resp = client.post("/api/transactions/confirm", json={
        "customer_name": "Cash Buyer",
        "type": "CASH_SALE",
        "amount_paise": 45000,  # ₹450.00
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["transaction"]["type"] == "CASH_SALE"
    assert data["transaction"]["customer_id"] is None
    assert data["customer"] is None

    # Customer count must still be 0
    custs = client.get("/api/customers").json()
    assert len(custs) == 0

    # Summary must show ₹450 in cash sales and 0 in credit
    summary = client.get("/api/summary").json()
    assert summary["total_cash_sales_paise"] == 45000
    assert summary["total_credit_paise"] == 0


def test_overpayment_rejection():
    """Rule 5: Reject payments that exceed current outstanding balance."""
    # 1. Give ₹200 credit
    c_resp = client.post("/api/transactions/confirm", json={
        "customer_name": "Ramu",
        "type": "CREDIT",
        "amount_paise": 20000,
    })
    cust_id = c_resp.json()["customer"]["id"]

    # 2. Try to pay ₹300 (exceeds ₹200)
    resp = client.post(f"/api/customers/{cust_id}/payments", json={
        "customer_id": cust_id,
        "amount_paise": 30000,
    })
    assert resp.status_code == 400
    assert "exceeds" in resp.json()["detail"].lower()


def test_invalid_amounts():
    """Reject non-positive amounts and immediate payment > total amount."""
    # Amount <= 0
    r1 = client.post("/api/transactions/confirm", json={
        "customer_name": "Test",
        "type": "CREDIT",
        "amount_paise": 0,
    })
    assert r1.status_code == 422

    # Immediate payment > gross amount
    r2 = client.post("/api/transactions/confirm", json={
        "customer_name": "Test",
        "type": "CREDIT",
        "amount_paise": 50000,
        "paid_now_paise": 70000,
    })
    assert r2.status_code == 400
    assert "cannot exceed" in r2.json()["detail"].lower()


def test_unconfirmed_transactions_not_saved():
    """Gate rule: Parsing a transcript must NEVER write to SQLite."""
    parse_resp = client.post("/api/voice/parse", json={
        "transcript": "Ramesh ku 1000 appu",
        "language": "te",
    })
    assert parse_resp.status_code == 200
    assert parse_resp.json()["status"] == "SUCCESS"

    # Database must remain empty!
    assert len(client.get("/api/customers").json()) == 0
    assert len(client.get("/api/transactions").json()) == 0


def test_duplicate_submission_prevention():
    """Rule 8: Prevent duplicate submissions from creating duplicate transactions."""
    payload = {
        "customer_name": "Naresh",
        "type": "CREDIT",
        "amount_paise": 35000,
        "idempotency_key": "unique-token-12345",
    }
    # First submit
    res1 = client.post("/api/transactions/confirm", json=payload)
    assert res1.status_code == 200
    tx_id_1 = res1.json()["transaction"]["id"]

    # Second submit with identical idempotency token
    res2 = client.post("/api/transactions/confirm", json=payload)
    assert res2.status_code == 200
    tx_id_2 = res2.json()["transaction"]["id"]

    # Must return the SAME transaction, not create a duplicate
    assert tx_id_1 == tx_id_2
    assert len(client.get("/api/transactions").json()) == 1


def test_customer_ledger_audit_history():
    """Verify full ledger history endpoint with credit and repayments."""
    # 1. Credit 1: ₹500
    client.post("/api/transactions/confirm", json={
        "customer_name": "Anil",
        "type": "CREDIT",
        "amount_paise": 50000,
    })
    # 2. Credit 2: ₹300
    client.post("/api/transactions/confirm", json={
        "customer_name": "Anil",
        "type": "CREDIT",
        "amount_paise": 30000,
    })
    # 3. Payment: ₹200
    client.post("/api/transactions/confirm", json={
        "customer_name": "Anil",
        "type": "PAYMENT",
        "amount_paise": 20000,
    })

    cust = client.get("/api/customers").json()[0]
    ledger = client.get(f"/api/customers/{cust['id']}/ledger").json()

    assert ledger["total_credit_paise"] == 80000
    assert ledger["total_payments_paise"] == 20000
    assert ledger["outstanding_balance_paise"] == 60000
    assert ledger["outstanding_balance_inr"] == "₹600.00"
    assert len(ledger["transactions"]) == 3
    assert len(ledger["payments"]) == 1


def test_voice_balance_query_with_sqlite_records():
    """Verify live voice balance query using actual SQLite records."""
    # Create customer "Ramesh" with ₹450 debt
    client.post("/api/transactions/confirm", json={
        "customer_name": "Ramesh",
        "type": "CREDIT",
        "amount_paise": 45000,
    })

    # 1. Telugu query
    q_te = client.post("/api/voice/query", json={"query": "రమేష్ ఎంత ఇవ్వాలి?", "language": "te"})
    assert q_te.status_code == 200
    data_te = q_te.json()
    assert data_te["customer_found"] is True
    assert data_te["customer_name"] == "Ramesh"
    assert data_te["outstanding_balance_paise"] == 45000
    assert "₹450.00" in data_te["spoken_response_te"]
    assert "బాకీ" in data_te["spoken_response_te"]

    # 2. Telugish query
    q_roman = client.post("/api/voice/query", json={"query": "Ramesh entha balance unnadu?", "language": "te"})
    assert q_roman.status_code == 200
    data_roman = q_roman.json()
    assert data_roman["customer_found"] is True
    assert data_roman["outstanding_balance_paise"] == 45000

    # 3. English query
    q_en = client.post("/api/voice/query", json={"query": "How much does Ramesh owe?", "language": "en"})
    assert q_en.status_code == 200
    data_en = q_en.json()
    assert data_en["customer_found"] is True
    assert "owes ₹450.00" in data_en["spoken_response_en"]

    # 4. Unknown customer query
    q_unk = client.post("/api/voice/query", json={"query": "Sita entha balance?", "language": "te"})
    assert q_unk.status_code == 200
    assert q_unk.json()["customer_found"] is False
    assert "కనబడలేదు" in q_unk.json()["spoken_response_te"]
