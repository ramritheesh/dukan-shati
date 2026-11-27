import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app.models import Customer, Transaction, PaymentRecord
from app.ledger import (
    get_or_create_customer,
    calculate_customer_balance,
    record_confirmed_transaction,
    get_customer_name_variants,
    COMMON_NAME_ALIASES,
    REVERSE_NAME_ALIASES,
)
from app.schemas import TransactionConfirmRequest


@pytest.fixture
def test_db_session():
    """Create isolated in-memory SQLite database for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_client(test_db_session):
    """Override get_db dependency for TestClient safely preserving any existing override."""
    def override_get_db():
        try:
            yield test_db_session
        finally:
            pass

    old_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    if old_override:
        app.dependency_overrides[get_db] = old_override
    else:
        app.dependency_overrides.pop(get_db, None)


def test_customer_name_variants_registered_aliases():
    """Verify bidirectional name variant expansion."""
    # Telugu to English
    assert "ramesh" in get_customer_name_variants("రమేష్")
    assert "రమేష్" in get_customer_name_variants("రమేష్")

    # English to Telugu
    assert "రమేష్" in get_customer_name_variants("Ramesh")
    assert "ramesh" in get_customer_name_variants("Ramesh")

    # Capitalization & whitespace handling
    assert "suresh" in get_customer_name_variants("  SURESH  ")
    assert "సురేష్" in get_customer_name_variants("  Suresh  ")


def test_unknown_names_remain_isolated():
    """Unknown names should never produce cross-script aliases or fuzzy merges."""
    kavitha_variants = get_customer_name_variants("Kavitha")
    assert kavitha_variants == ["kavitha"]

    pooja_variants = get_customer_name_variants("Pooja")
    assert pooja_variants == ["pooja"]


def test_telugu_credit_english_payment_same_customer(test_db_session):
    """
    Test Requirements A, B, C:
    1. Customer created via Telugu 'రమేష్' with ₹500 credit.
    2. English 'Ramesh' lookup must return the exact same customer ID.
    3. Exactly one customer record must exist.
    4. Payment of ₹200 from 'Ramesh' must be accepted and leave ₹300 outstanding.
    """
    # 1. Record Telugu credit transaction of ₹500 (50,000 paise)
    credit_req = TransactionConfirmRequest(
        customer_name="రమేష్",
        type="CREDIT",
        amount_paise=50000,
        paid_now_paise=0,
        items="groceries",
        original_transcript="రమేష్ కి 500 రూపాయలు అప్పు",
        language="te",
        idempotency_key="tx-credit-te-1",
    )
    tx, _, customer, balance = record_confirmed_transaction(test_db_session, credit_req)
    assert customer.id == 1
    assert customer.name == "రమేష్"
    assert balance == 50000

    # 2. English lookup must return the same customer
    cust_en = get_or_create_customer(test_db_session, "Ramesh")
    assert cust_en.id == customer.id
    assert cust_en.name == "రమేష్"  # Original display name preserved

    # Ensure only 1 customer exists in database
    all_customers = test_db_session.query(Customer).all()
    assert len(all_customers) == 1

    # 3. Record English payment of ₹200 (20,000 paise)
    pay_req = TransactionConfirmRequest(
        customer_name="Ramesh",
        type="PAYMENT",
        amount_paise=20000,
        paid_now_paise=0,
        items=None,
        original_transcript="ramesh paid 200 rupees",
        language="en",
        idempotency_key="tx-pay-en-1",
    )
    pay_tx, payment_rec, updated_cust, new_balance = record_confirmed_transaction(test_db_session, pay_req)
    assert pay_tx.customer_id == customer.id
    assert payment_rec.customer_id == customer.id
    assert updated_cust.id == customer.id
    assert updated_cust.name == "రమేష్"
    assert new_balance == 30000  # ₹300.00 outstanding

    # 4. Test Requirement D: Subsequent Telugu payment of ₹100 leaves ₹200
    pay_te_req = TransactionConfirmRequest(
        customer_name="రమేష్",
        type="PAYMENT",
        amount_paise=10000,
        paid_now_paise=0,
        items=None,
        original_transcript="రమేష్ 100 జమ",
        language="te",
        idempotency_key="tx-pay-te-2",
    )
    _, _, _, final_balance = record_confirmed_transaction(test_db_session, pay_te_req)
    assert final_balance == 20000  # ₹200.00 outstanding
    assert test_db_session.query(Customer).count() == 1


def test_english_credit_telugu_payment_same_customer(test_db_session):
    """
    Inverse test:
    Customer created in English ('Suresh'), payment made in Telugu ('సురేష్').
    """
    credit_req = TransactionConfirmRequest(
        customer_name="Suresh",
        type="CREDIT",
        amount_paise=40000,
        paid_now_paise=0,
        items="oil",
        original_transcript="Suresh owes 400 rupees",
        language="en",
        idempotency_key="tx-credit-en-2",
    )
    tx, _, customer, balance = record_confirmed_transaction(test_db_session, credit_req)
    assert customer.name == "Suresh"
    assert balance == 40000

    # Telugu payment of ₹150 (15,000 paise)
    pay_req = TransactionConfirmRequest(
        customer_name="సురేష్",
        type="PAYMENT",
        amount_paise=15000,
        paid_now_paise=0,
        items=None,
        original_transcript="సురేష్ 150 జమ",
        language="te",
        idempotency_key="tx-pay-te-3",
    )
    pay_tx, _, updated_cust, new_balance = record_confirmed_transaction(test_db_session, pay_req)
    assert pay_tx.customer_id == customer.id
    assert updated_cust.id == customer.id
    assert updated_cust.name == "Suresh"  # Original display name preserved
    assert new_balance == 25000  # ₹250.00
    assert test_db_session.query(Customer).count() == 1


def test_all_registered_alias_pairs_bidirectional(test_db_session):
    """
    Test Requirement E:
    Verify every alias pair in COMMON_NAME_ALIASES maps bidirectionally
    to the same customer.
    """
    for te_name, en_name in COMMON_NAME_ALIASES.items():
        # Clean session per pair
        test_db_session.query(PaymentRecord).delete()
        test_db_session.query(Transaction).delete()
        test_db_session.query(Customer).delete()
        test_db_session.commit()

        # 1. Create with Telugu
        c1 = get_or_create_customer(test_db_session, te_name)
        assert c1.name == te_name

        # 2. Lookup with English
        c2 = get_or_create_customer(test_db_session, en_name.title())
        assert c2.id == c1.id
        assert c2.name == te_name  # Display name preserved
        assert test_db_session.query(Customer).count() == 1


def test_unknown_names_create_separate_customers(test_db_session):
    """
    Test Requirement F:
    Ensure non-aliased distinct names are never mistakenly merged.
    """
    c1 = get_or_create_customer(test_db_session, "Kavitha")
    c2 = get_or_create_customer(test_db_session, "Pooja")
    c3 = get_or_create_customer(test_db_session, "Anand")

    assert c1.id != c2.id
    assert c2.id != c3.id
    assert c1.id != c3.id
    assert test_db_session.query(Customer).count() == 3


def test_overpayment_rejected_across_scripts(test_client, test_db_session):
    """
    Rule 5 enforcement:
    Telugu customer 'రమేష్' owes ₹500. An English payment of ₹600 from 'Ramesh'
    must be rejected because 60000 > 50000.
    """
    # Create ₹500 credit in Telugu
    test_client.post("/api/transactions/confirm", json={
        "customer_name": "రమేష్",
        "type": "CREDIT",
        "amount_paise": 50000,
        "paid_now_paise": 0,
        "language": "te",
        "idempotency_key": "tx-overpay-credit-1",
    })

    # Attempt ₹600 payment in English
    resp = test_client.post("/api/transactions/confirm", json={
        "customer_name": "Ramesh",
        "type": "PAYMENT",
        "amount_paise": 60000,
        "paid_now_paise": 0,
        "language": "en",
        "idempotency_key": "tx-overpay-attempt-1",
    })
    assert resp.status_code == 400
    assert "exceeds" in resp.json()["detail"].lower()


def test_voice_balance_query_cross_script(test_client):
    """
    Voice query cross-script consistency:
    Customer created in Telugu 'రమేష్' with ₹500 credit.
    Balance inquiry in English 'How much does Ramesh owe?' must return customer record.
    """
    # 1. Create credit
    test_client.post("/api/transactions/confirm", json={
        "customer_name": "రమేష్",
        "type": "CREDIT",
        "amount_paise": 50000,
        "paid_now_paise": 0,
        "language": "te",
        "idempotency_key": "tx-voice-credit-1",
    })

    # 2. English query
    query_resp = test_client.post("/api/voice/query", json={
        "query": "How much does Ramesh owe?",
        "language": "en",
    })
    assert query_resp.status_code == 200
    data = query_resp.json()
    assert data["customer_found"] is True
    assert data["customer_name"] == "రమేష్"
    assert data["outstanding_balance_paise"] == 50000
    assert data["outstanding_balance_inr"] == "₹500.00"
