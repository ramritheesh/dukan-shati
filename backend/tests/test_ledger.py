import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Customer, Transaction, PaymentRecord
from app.ledger import (
    rupees_to_paise,
    paise_to_rupees,
    format_inr,
    calculate_customer_balance,
    update_customer_balance_atomic,
)

# In-memory SQLite for testing ledger logic
@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_paise_conversion_accuracy():
    """Verify exact integer paise conversions with zero float imprecision."""
    assert rupees_to_paise(500) == 50000
    assert rupees_to_paise(12.50) == 1250
    assert rupees_to_paise("99.99") == 9999
    assert str(paise_to_rupees(50000)) == "500.00"
    assert str(paise_to_rupees(1250)) == "12.50"
    assert format_inr(50000) == "₹500.00"
    assert format_inr(1250) == "₹12.50"


def test_cash_sale_does_not_affect_customer_debt(db_session):
    """
    CRITICAL RULE: Cash sales must be separate from customer credit.
    Cash sales MUST NOT create customer debt.
    """
    customer = Customer(name="Ramesh", normalized_name="ramesh", cached_balance_paise=0)
    db_session.add(customer)
    db_session.commit()

    # Direct cash sale of ₹1000 (100,000 paise)
    cash_tx = Transaction(
        customer_id=customer.id,
        customer_name_raw="Ramesh",
        type="CASH_SALE",
        amount_paise=100000,
        status="CONFIRMED",
    )
    db_session.add(cash_tx)
    db_session.commit()

    # Balance must remain exactly 0 paise
    balance = calculate_customer_balance(db_session, customer.id)
    assert balance == 0, f"Expected 0 balance for cash sale, got {balance}"

    updated = update_customer_balance_atomic(db_session, customer.id)
    assert updated == 0
    assert customer.cached_balance_paise == 0


def test_credit_and_partial_payments(db_session):
    """
    Test credit transaction with multiple partial payments in integer paise.
    """
    customer = Customer(name="Suresh", normalized_name="suresh", cached_balance_paise=0)
    db_session.add(customer)
    db_session.commit()

    # 1. Shopkeeper gives ₹500 credit (50,000 paise)
    credit_tx = Transaction(
        customer_id=customer.id,
        customer_name_raw="Suresh",
        type="CREDIT",
        amount_paise=50000,
        status="CONFIRMED",
    )
    db_session.add(credit_tx)
    db_session.commit()

    # Suresh now owes 50,000 paise (₹500)
    bal1 = update_customer_balance_atomic(db_session, customer.id)
    assert bal1 == 50000
    assert customer.cached_balance_paise == 50000

    # 2. Suresh makes first partial payment of ₹200 (20,000 paise)
    payment1 = PaymentRecord(
        customer_id=customer.id,
        transaction_id=credit_tx.id,
        amount_paise=20000,
        payment_method="CASH",
    )
    db_session.add(payment1)
    db_session.commit()

    bal2 = update_customer_balance_atomic(db_session, customer.id)
    assert bal2 == 30000  # Remaining ₹300 (30,000 paise)
    assert customer.cached_balance_paise == 30000

    # 3. Suresh makes second partial payment of ₹150 (15,000 paise)
    payment2 = PaymentRecord(
        customer_id=customer.id,
        transaction_id=credit_tx.id,
        amount_paise=15000,
        payment_method="UPI",
    )
    db_session.add(payment2)
    db_session.commit()

    bal3 = update_customer_balance_atomic(db_session, customer.id)
    assert bal3 == 15000  # Remaining ₹150 (15,000 paise)
    assert customer.cached_balance_paise == 15000

    # 4. Suresh pays final ₹150 (15,000 paise)
    payment3 = PaymentRecord(
        customer_id=customer.id,
        transaction_id=credit_tx.id,
        amount_paise=15000,
        payment_method="CASH",
    )
    db_session.add(payment3)
    db_session.commit()

    bal4 = update_customer_balance_atomic(db_session, customer.id)
    assert bal4 == 0  # Fully settled!
    assert customer.cached_balance_paise == 0


def test_unconfirmed_credit_does_not_create_debt(db_session):
    """
    Pending or cancelled credit transactions must not affect balance.
    """
    customer = Customer(name="Kiran", normalized_name="kiran", cached_balance_paise=0)
    db_session.add(customer)
    db_session.commit()

    pending_tx = Transaction(
        customer_id=customer.id,
        customer_name_raw="Kiran",
        type="CREDIT",
        amount_paise=75000,
        status="PENDING_CONFIRMATION",
    )
    db_session.add(pending_tx)
    db_session.commit()

    assert calculate_customer_balance(db_session, customer.id) == 0
