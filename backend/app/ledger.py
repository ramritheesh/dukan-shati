from decimal import Decimal
from typing import Union, Optional, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Customer, Transaction, PaymentRecord
from app.schemas import TransactionConfirmRequest, PaymentRecordCreate


def rupees_to_paise(rupees: Union[float, int, str, Decimal]) -> int:
    """
    Convert a rupee value (e.g. 500 or 12.50) to integer paise (50000 or 1250).
    Uses Decimal to avoid floating-point imprecision.
    """
    if isinstance(rupees, (int, str)):
        d = Decimal(str(rupees))
    elif isinstance(rupees, float):
        d = Decimal(str(round(rupees, 2)))
    elif isinstance(rupees, Decimal):
        d = rupees
    else:
        raise ValueError(f"Unsupported rupee type: {type(rupees)}")
    
    return int((d * Decimal(100)).quantize(Decimal("1")))


def paise_to_rupees(paise: int) -> Decimal:
    """
    Convert integer paise to Decimal rupees with 2 decimal places.
    """
    return (Decimal(paise) / Decimal(100)).quantize(Decimal("0.01"))


def format_inr(paise: int) -> str:
    """
    Format integer paise as Indian Rupee string (e.g. 50000 -> ₹500.00).
    """
    rupees = paise_to_rupees(paise)
    return f"₹{rupees:,.2f}"


# Bidirectional Cross-Script Name Aliases for Kirana Shop Customers (Telugu Unicode <-> Romanized / English)
COMMON_NAME_ALIASES: dict[str, str] = {
    "రమేష్": "ramesh",
    "సురేష్": "suresh",
    "కిరణ్": "kiran",
    "వెంకట్": "venkat",
    "రాము": "ramu",
    "రాజు": "raju",
    "అనిల్": "anil",
    "నరేష్": "naresh",
    "కృష్ణ": "krishna",
    "మహేష్": "mahesh",
}

REVERSE_NAME_ALIASES: dict[str, str] = {v: k for k, v in COMMON_NAME_ALIASES.items()}


def get_customer_name_variants(customer_name: str) -> list[str]:
    """
    Returns normalized name variants for deterministic cross-script matching.
    Supports bidirectional mapping: Telugu Unicode <-> Romanized/English.
    Only registered exact aliases are matched; unknown names return [norm_name]
    to strictly prevent unintended fuzzy collisions.
    """
    raw = customer_name.strip()
    norm = raw.lower()
    variants = [norm]
    if norm in COMMON_NAME_ALIASES:
        variants.append(COMMON_NAME_ALIASES[norm])
    if norm in REVERSE_NAME_ALIASES:
        variants.append(REVERSE_NAME_ALIASES[norm])
    return variants


def get_or_create_customer(db: Session, customer_name: str) -> Customer:
    """
    Finds existing customer by normalized name (including bidirectional
    cross-script aliases) or creates a new one. Preserves the existing
    customer's display name and ID.
    """
    raw_name = customer_name.strip()
    norm_name = raw_name.lower()
    search_names = get_customer_name_variants(raw_name)

    customer = db.query(Customer).filter(Customer.normalized_name.in_(search_names)).first()
    if not customer:
        customer = Customer(
            name=raw_name.title() if raw_name.isascii() else raw_name,
            normalized_name=norm_name,
            cached_balance_paise=0,
        )
        db.add(customer)
        db.flush()  # Flush to assign customer.id
    return customer


def calculate_customer_balance(db: Session, customer_id: int) -> int:
    """
    Calculate customer outstanding balance strictly from:
    (Confirmed Credit Transactions) - (Confirmed Payment Records).
    
    FINANCIAL RULES:
    1. Only 'CREDIT' transactions with status 'CONFIRMED' create debt.
    2. 'CASH_SALE' transactions NEVER create or affect customer debt.
    3. Payments are tracked in payment_records table.
    
    Returns:
    - Positive integer: Customer owes money (Udhar)
    - Zero: Fully settled
    - Negative integer: Customer has paid advance
    """
    total_credit_paise = (
        db.query(func.coalesce(func.sum(Transaction.amount_paise), 0))
        .filter(
            Transaction.customer_id == customer_id,
            Transaction.type == "CREDIT",
            Transaction.status == "CONFIRMED",
        )
        .scalar()
    ) or 0

    total_payments_paise = (
        db.query(func.coalesce(func.sum(PaymentRecord.amount_paise), 0))
        .filter(PaymentRecord.customer_id == customer_id)
        .scalar()
    ) or 0

    return int(total_credit_paise - total_payments_paise)


def update_customer_balance_atomic(db: Session, customer_id: int) -> int:
    """
    Recalculates customer balance from underlying confirmed records and
    atomically updates the customer's cached_balance_paise.
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).with_for_update().first()
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")

    new_balance_paise = calculate_customer_balance(db, customer_id)
    customer.cached_balance_paise = new_balance_paise
    db.flush()
    return new_balance_paise


def record_confirmed_transaction(
    db: Session, 
    req: TransactionConfirmRequest
) -> Tuple[Transaction, Optional[PaymentRecord], Optional[Customer], int]:
    """
    Atomically records a confirmed transaction with optional immediate payment.
    Enforces idempotency, overpayment prevention, and cash sale isolation.
    """
    # 1. Idempotency Check
    if req.idempotency_key:
        existing_tx = db.query(Transaction).filter(
            Transaction.idempotency_key == req.idempotency_key
        ).first()
        if existing_tx:
            # Already created - return existing records
            existing_payment = (
                db.query(PaymentRecord)
                .filter(PaymentRecord.transaction_id == existing_tx.id)
                .first()
            )
            customer = existing_tx.customer
            balance = customer.cached_balance_paise if customer else 0
            return existing_tx, existing_payment, customer, balance

    try:
        # Case A: CASH_SALE (Completely separate from customer credit)
        if req.type == "CASH_SALE":
            tx = Transaction(
                customer_id=None,
                customer_name_raw=req.customer_name or "Cash Sale (నగదు అమ్మకం)",
                type="CASH_SALE",
                amount_paise=req.amount_paise,
                items=req.items,
                original_transcript=req.original_transcript,
                language=req.language,
                status="CONFIRMED",
                notes=req.notes,
                idempotency_key=req.idempotency_key,
            )
            db.add(tx)
            db.commit()
            db.refresh(tx)
            return tx, None, None, 0

        # Case B: CREDIT (Udhar / Appu)
        elif req.type == "CREDIT":
            if req.paid_now_paise > req.amount_paise:
                raise ValueError(
                    f"Immediate payment ({format_inr(req.paid_now_paise)}) cannot exceed total purchase amount ({format_inr(req.amount_paise)})"
                )

            customer = get_or_create_customer(db, req.customer_name)

            tx = Transaction(
                customer_id=customer.id,
                customer_name_raw=req.customer_name,
                type="CREDIT",
                amount_paise=req.amount_paise,
                items=req.items,
                original_transcript=req.original_transcript,
                language=req.language,
                status="CONFIRMED",
                notes=req.notes,
                idempotency_key=req.idempotency_key,
            )
            db.add(tx)
            db.flush()

            payment_record = None
            if req.paid_now_paise > 0:
                payment_record = PaymentRecord(
                    customer_id=customer.id,
                    transaction_id=tx.id,
                    amount_paise=req.paid_now_paise,
                    payment_method="CASH",
                    notes="Immediate payment at time of purchase",
                    idempotency_key=f"pay-{req.idempotency_key}" if req.idempotency_key else None,
                )
                db.add(payment_record)
                db.flush()

            # Atomically update balance
            new_balance = update_customer_balance_atomic(db, customer.id)
            db.commit()
            db.refresh(tx)
            if payment_record:
                db.refresh(payment_record)
            db.refresh(customer)
            return tx, payment_record, customer, new_balance

        # Case C: PAYMENT (Jama / Chellimpu)
        elif req.type == "PAYMENT":
            customer = get_or_create_customer(db, req.customer_name)
            
            # Rule 5: Reject payments that exceed current outstanding balance
            current_balance = calculate_customer_balance(db, customer.id)
            if current_balance <= 0:
                raise ValueError(
                    f"{customer.name} has no outstanding balance ({format_inr(current_balance)}). Payment rejected."
                )
            if req.amount_paise > current_balance:
                raise ValueError(
                    f"Payment amount ({format_inr(req.amount_paise)}) exceeds {customer.name}'s current balance of {format_inr(current_balance)}."
                )

            tx = Transaction(
                customer_id=customer.id,
                customer_name_raw=req.customer_name,
                type="PAYMENT",
                amount_paise=req.amount_paise,
                items=req.items,
                original_transcript=req.original_transcript,
                language=req.language,
                status="CONFIRMED",
                notes=req.notes,
                idempotency_key=req.idempotency_key,
            )
            db.add(tx)
            db.flush()

            payment_record = PaymentRecord(
                customer_id=customer.id,
                transaction_id=tx.id,
                amount_paise=req.amount_paise,
                payment_method="CASH",
                notes=req.notes or "Full/partial account repayment",
                idempotency_key=f"pay-{req.idempotency_key}" if req.idempotency_key else None,
            )
            db.add(payment_record)
            db.flush()

            new_balance = update_customer_balance_atomic(db, customer.id)
            db.commit()
            db.refresh(tx)
            db.refresh(payment_record)
            db.refresh(customer)
            return tx, payment_record, customer, new_balance

        else:
            raise ValueError(f"Unknown transaction type: {req.type}")

    except Exception:
        db.rollback()
        raise


def record_subsequent_payment(
    db: Session, 
    customer_id: int, 
    req: PaymentRecordCreate
) -> Tuple[PaymentRecord, int]:
    """
    Records a subsequent payment against customer credit.
    Enforces Rule 5 (overpayment prevention) and atomic balance updates.
    """
    # Idempotency check
    if req.idempotency_key:
        existing = db.query(PaymentRecord).filter(
            PaymentRecord.idempotency_key == req.idempotency_key
        ).first()
        if existing:
            customer = db.query(Customer).filter(Customer.id == customer_id).first()
            return existing, customer.cached_balance_paise if customer else 0

    try:
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise ValueError(f"Customer with ID {customer_id} does not exist.")

        # Check current balance
        current_balance = calculate_customer_balance(db, customer_id)
        if current_balance <= 0:
            raise ValueError(
                f"{customer.name} has no outstanding debt ({format_inr(current_balance)}). Payment rejected."
            )
        if req.amount_paise > current_balance:
            raise ValueError(
                f"Payment ({format_inr(req.amount_paise)}) exceeds current balance of {format_inr(current_balance)}."
            )

        payment = PaymentRecord(
            customer_id=customer_id,
            transaction_id=req.transaction_id,
            amount_paise=req.amount_paise,
            payment_method=req.payment_method,
            notes=req.notes,
            idempotency_key=req.idempotency_key,
        )
        db.add(payment)
        db.flush()

        new_balance = update_customer_balance_atomic(db, customer_id)
        db.commit()
        db.refresh(payment)
        return payment, new_balance

    except Exception:
        db.rollback()
        raise


def get_summary_stats(db: Session) -> dict:
    """
    Computes real-time totals for the shop dashboard.
    """
    total_credit = (
        db.query(func.coalesce(func.sum(Transaction.amount_paise), 0))
        .filter(Transaction.type == "CREDIT", Transaction.status == "CONFIRMED")
        .scalar()
    ) or 0

    total_payments = (
        db.query(func.coalesce(func.sum(PaymentRecord.amount_paise), 0))
        .scalar()
    ) or 0

    total_cash_sales = (
        db.query(func.coalesce(func.sum(Transaction.amount_paise), 0))
        .filter(Transaction.type == "CASH_SALE", Transaction.status == "CONFIRMED")
        .scalar()
    ) or 0

    active_customers = (
        db.query(Customer)
        .filter(Customer.cached_balance_paise > 0)
        .count()
    )

    total_transactions = db.query(Transaction).count()

    return {
        "total_credit_paise": int(total_credit),
        "total_credit_inr": format_inr(int(total_credit)),
        "total_payments_paise": int(total_payments),
        "total_payments_inr": format_inr(int(total_payments)),
        "total_cash_sales_paise": int(total_cash_sales),
        "total_cash_sales_inr": format_inr(int(total_cash_sales)),
        "active_customers_count": int(active_customers),
        "total_transactions_count": int(total_transactions),
    }
