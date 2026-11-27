from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import Customer, Transaction, PaymentRecord
from app.schemas import (
    CustomerResponse,
    CustomerLedgerResponse,
    CustomerBalanceResponse,
    TransactionResponse,
    PaymentRecordResponse,
    PaymentRecordCreate,
)
from app.ledger import (
    calculate_customer_balance,
    record_subsequent_payment,
    format_inr,
)

router = APIRouter(prefix="/api/customers", tags=["Customers & Ledger"])


@router.get("", response_model=List[CustomerResponse])
def list_customers(db: Session = Depends(get_db)):
    """
    Lists all customers with their current cached balance.
    """
    customers = db.query(Customer).order_by(Customer.name.asc()).all()
    return [
        CustomerResponse(
            id=c.id,
            name=c.name,
            phone=c.phone,
            cached_balance_paise=c.cached_balance_paise,
            balance_inr=format_inr(c.cached_balance_paise),
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in customers
    ]


@router.get("/{customer_id}/balance", response_model=CustomerBalanceResponse)
def get_customer_balance(customer_id: int, db: Session = Depends(get_db)):
    """
    Calculates and returns the exact live balance for a customer.
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found"
        )

    balance_paise = calculate_customer_balance(db, customer_id)
    
    if balance_paise > 0:
        label_te = "బాకీ ఉన్నారు (అప్పు)"
        label_en = "Owes Shop (Credit Due)"
    elif balance_paise == 0:
        label_te = "లెక్క సమానం (బ్యాలెన్స్ నిల్)"
        label_en = "Settled (Zero Balance)"
    else:
        label_te = "అడ్వాన్స్ చెల్లించారు"
        label_en = "Advance Paid"

    return CustomerBalanceResponse(
        customer_id=customer.id,
        customer_name=customer.name,
        outstanding_balance_paise=balance_paise,
        outstanding_balance_inr=format_inr(balance_paise),
        status_label_te=label_te,
        status_label_en=label_en,
    )


@router.get("/{customer_id}/ledger", response_model=CustomerLedgerResponse)
def get_customer_ledger(customer_id: int, db: Session = Depends(get_db)):
    """
    Full audit ledger for a customer including transactions, payments, and totals.
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found"
        )

    # All confirmed transactions for customer
    transactions = (
        db.query(Transaction)
        .filter(Transaction.customer_id == customer_id)
        .order_by(Transaction.created_at.desc())
        .all()
    )

    # All payments for customer
    payments = (
        db.query(PaymentRecord)
        .filter(PaymentRecord.customer_id == customer_id)
        .order_by(PaymentRecord.created_at.desc())
        .all()
    )

    total_credit = sum(t.amount_paise for t in transactions if t.type == "CREDIT" and t.status == "CONFIRMED")
    total_payments = sum(p.amount_paise for p in payments)
    outstanding_paise = total_credit - total_payments

    return CustomerLedgerResponse(
        customer=CustomerResponse(
            id=customer.id,
            name=customer.name,
            phone=customer.phone,
            cached_balance_paise=outstanding_paise,
            balance_inr=format_inr(outstanding_paise),
            created_at=customer.created_at,
            updated_at=customer.updated_at,
        ),
        total_credit_paise=total_credit,
        total_credit_inr=format_inr(total_credit),
        total_payments_paise=total_payments,
        total_payments_inr=format_inr(total_payments),
        outstanding_balance_paise=outstanding_paise,
        outstanding_balance_inr=format_inr(outstanding_paise),
        transactions=[
            TransactionResponse(
                id=t.id,
                customer_id=t.customer_id,
                customer_name_raw=t.customer_name_raw,
                type=t.type,
                amount_paise=t.amount_paise,
                items=t.items,
                original_transcript=t.original_transcript,
                language=t.language,
                status=t.status,
                notes=t.notes,
                amount_inr=format_inr(t.amount_paise),
                created_at=t.created_at,
            )
            for t in transactions
        ],
        payments=[
            PaymentRecordResponse(
                id=p.id,
                customer_id=p.customer_id,
                transaction_id=p.transaction_id,
                amount_paise=p.amount_paise,
                payment_method=p.payment_method,
                notes=p.notes,
                amount_inr=format_inr(p.amount_paise),
                created_at=p.created_at,
            )
            for p in payments
        ],
    )


@router.post("/{customer_id}/payments", response_model=PaymentRecordResponse)
def make_subsequent_payment(
    customer_id: int,
    req: PaymentRecordCreate,
    db: Session = Depends(get_db)
):
    """
    Records a subsequent payment against customer debt.
    Validates that payment does not exceed current outstanding balance (Rule 5).
    """
    try:
        payment, updated_bal = record_subsequent_payment(db, customer_id, req)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record payment: {str(exc)}"
        )

    return PaymentRecordResponse(
        id=payment.id,
        customer_id=payment.customer_id,
        transaction_id=payment.transaction_id,
        amount_paise=payment.amount_paise,
        payment_method=payment.payment_method,
        notes=payment.notes,
        amount_inr=format_inr(payment.amount_paise),
        created_at=payment.created_at,
    )
